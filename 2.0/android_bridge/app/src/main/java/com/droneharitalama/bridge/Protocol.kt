package com.droneharitalama.bridge

import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.nio.ByteBuffer
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.math.abs

/**
 * İletişim sözleşmesi, sürüm 3: 2.0/docs/bilesenler/KOPRU.md. PC'deki karşılığı 2.0/src/kasif/protocol.py; iki taraftaki
 * sabitleri, video başlığını, kimlik kanıtını ve imzaları 2.0/tests/unit/test_protocol.py karşılaştırır.
 *
 * Bu dosyada Android'e bağlı bir şey yok: JVM'de birim testiyle denenir (ProtocolTest.kt).
 */
object Protocol {
    const val VERSION = 3                  // 2: kimlik doğrulama, video başlığında sıra numarası; 3: her satır ve kare imzalı
    const val CONTROL_PORT = 9000
    const val VIDEO_PORT = 9001

    const val TELEMETRY_PERIOD_MS = 100L   // 10 Hz
    const val STICK_PERIOD_MS = 50L        // 20 Hz (DJI önerisi 5–25 Hz)
    const val STICK_TIMEOUT_MS = 500L      // stick gelmezse hover
    const val RELEASE_TIMEOUT_MS = 10000L  // yer istasyonu kopunca Virtual Stick bu kadar sonra kapanır; drone 0,5 s'de
                                           // havada durmuştur, çubuğa dokunan pilot beklemeden devralır. 1 s iken kısa
                                           // ağ kopmaları keşfi bitiriyordu (2026-12-19)
    const val CLIENT_SILENCE_MS = 1500     // bu süre mesaj gelmezse yer istasyonu kopmuş sayılır (PC 500 ms'de bir ping atar)
    const val AUTH_TIMEOUT_MS = 2000       // PC bu sürede kimliğini kanıtlamazsa bağlantı kapanır
    const val MAX_LINE_BYTES = 65536       // 64 KB; daha uzun satır bozuk sayılır, bağlantı kapanır (K8)
    const val VIDEO_QUEUE_FRAMES = 15      // ~0,5 s; ağ yavaşlarsa kareler bundan fazla bayatlamasın (K3)
    const val VIDEO_BUFFER_BYTES = 65536   // soketin yollama tamponu: ~0,15 s'lik görüntü. Sistemin seçtiği megabaytlık
                                           // tampon yavaş ağda saniyelerce bayat görüntü biriktiriyor, telemetri ve
                                           // çubuk onun arkasında bekliyordu (gidiş-dönüş 2,6 s; 2026-12-19)
    const val CONTROL_TRAFFIC_CLASS = 0xB8 // kontrol satırları Wi-Fi'da görüntünün önüne geçsin (DSCP EF)
    const val KEY_BYTES = 32               // ortak gizli anahtar
    const val NONCE_BYTES = 16             // her bağlantıda yeni, rastgele soru
    const val TAG_BYTES = 16               // imzanın (HMAC-SHA256) kısaltılmış boyu: 128 bit
    const val PC_LABEL = "gs"              // imzalardaki yön etiketleri: PC'nin ve köprünün yazdıkları
    const val BRIDGE_LABEL = "bridge"

    const val PILOT_STICK = 0.15           // kumandanın çubuğu bundan çok itilirse kontrol pilota (PC'de autopilot.py)

    const val MAX_HORIZONTAL_MPS = 3.0
    const val MAX_VERTICAL_MPS = 2.0
    const val MAX_YAW_RATE_DPS = 60.0

    // İzin verilen ayar değerleri (DJI enum adları). Kumandadan durdurmayı kapatan NEVER bilerek yok.
    val URGENT_STOP_MODES = listOf("IN_OUT_WHEN_BREAKDOWN", "IN_OUT_ALWAYS")
    val FAILSAFE_ACTIONS = listOf("HOVER", "LANDING", "GOHOME")

    const val CODEC_H264 = 1
    const val CODEC_H265 = 2
    const val FLAG_KEYFRAME = 0x01
    const val VIDEO_HEADER_SIZE = 32
    private val MAGIC = "DHV1".toByteArray(Charsets.US_ASCII)

    private val random = SecureRandom()

    fun clamp(v: Double, limit: Double): Double =
        if (v.isNaN()) 0.0 else v.coerceIn(-limit, limit)

    enum class Watchdog { SEND, HOVER, RELEASE }

    /** Virtual Stick döngüsünün her adımındaki emniyet kararı (KOPRU.md, güvenlik davranışı). Zamanlar ms. */
    fun watchdog(now: Long, lastStickAt: Long, clientConnected: Boolean, clientGoneAt: Long): Watchdog = when {
        !clientConnected && clientGoneAt > 0 && now - clientGoneAt > RELEASE_TIMEOUT_MS -> Watchdog.RELEASE
        now - lastStickAt > STICK_TIMEOUT_MS -> Watchdog.HOVER
        else -> Watchdog.SEND
    }

    /** Pilot kumandanın bir çubuğunu itti mi? Değerler −1…1; henüz hiç gelmemiş çubuk (null) itilmemiş sayılır. */
    fun touched(sticks: List<Double?>): Boolean = sticks.any { it != null && abs(it) > PILOT_STICK }

    const val BATTERY_LOW = 30    // drone'un pili bunun altında turuncu ...
    const val BATTERY_EMPTY = 20  // ... bunun altında kırmızı yazılır

    /** Ekranın köşesindeki büyük yazı: drone'un kalan pili ve DJI'ın tahmin ettiği uçuş süresi (sahibinin isteği, 2026-12-20). */
    fun batteryText(percent: Int?, remainingS: Int?): String {
        val minutes = remainingS?.takeIf { percent != null && it > 0 }?.let { "  ~${it / 60} dk" } ?: ""
        return "Drone pili ${percent?.let { "%$it" } ?: "—"}$minutes"
    }

    /**
     * Big-endian 32 bayt: imza, kodek, bayraklar, sıra numarası, genişlik, yükseklik, t_bridge, pts, uzunluk.
     * Sıra numarası köprünün DJI'dan aldığı her karede bir artar ve 65 536'da başa döner. Köprünün attığı kareler
     * numarada boşluk bırakır; PC kaybın köprüde mi radyoda mı olduğunu böyle ayırır.
     */
    fun videoHeader(
        codec: Int, keyframe: Boolean, seq: Int, width: Int, height: Int, tBridge: Long, pts: Long, length: Int
    ): ByteArray =
        ByteBuffer.allocate(VIDEO_HEADER_SIZE).apply {
            put(MAGIC)
            put(codec.toByte())
            put((if (keyframe) FLAG_KEYFRAME else 0).toByte())
            putShort(seq.toShort())
            putShort(width.toShort())
            putShort(height.toShort())
            putLong(tBridge)
            putLong(pts)
            putInt(length)
        }.array()

    // ---- kimlik doğrulama (G1) --------------------------------------------------------

    /** Yeni, rastgele bir soru (onaltılık). */
    fun nonce(): String = hex(ByteArray(NONCE_BYTES).also { random.nextBytes(it) })

    fun isNonce(text: String): Boolean = text.length == 2 * NONCE_BYTES && text.all { it in HEX_DIGITS }

    /** local.properties'teki BRIDGE_KEY: 64 onaltılık karakter (küçük harf). Uymazsa null; köprü kimseyi doğrulamaz. */
    fun parseKey(text: String): ByteArray? {
        if (text.length != 2 * KEY_BYTES || !text.all { it in HEX_DIGITS }) return null
        return ByteArray(KEY_BYTES) { text.substring(2 * it, 2 * it + 2).toInt(16).toByte() }
    }

    /**
     * Kimlik kanıtı: HMAC-SHA256(anahtar, "kasif <etiket> <soru1> <soru2>"), onaltılık. Anahtar ağda dolaşmaz, yalnız
     * kanıt dolaşır. Sorular her bağlantıda yeni olduğu için kaydedilmiş bir kanıt işe yaramaz. Etiket, bir tarafın
     * kanıtının öteki taraf için kullanılmasını önler:
     * - PC'nin kanıtı: proof(anahtar, "gs", köprünün sorusu, PC'nin sorusu);
     * - köprünün kanıtı: proof(anahtar, "bridge", PC'nin sorusu, köprünün sorusu).
     */
    fun proof(key: ByteArray, label: String, first: String, second: String): String =
        hex(hmac(key, "kasif $label $first $second".toByteArray(Charsets.UTF_8)))

    /** PC'nin auth mesajı kimliğini kanıtlıyor mu? Alanlar mesajdan olduğu gibi gelir. */
    fun pcProven(key: ByteArray, bridgeNonce: String, type: String, proto: Int, pcNonce: String, mac: String): Boolean =
        type == "auth" && proto == VERSION && isNonce(pcNonce) && sameProof(proof(key, "gs", bridgeNonce, pcNonce), mac)

    /** Kanıtları sabit sürede karşılaştırır: yanıtın süresinden doğru kanıt tahmin edilemesin. */
    fun sameProof(expected: String, received: String): Boolean =
        MessageDigest.isEqual(expected.toByteArray(Charsets.UTF_8), received.toByteArray(Charsets.UTF_8))

    fun hex(bytes: ByteArray): String = bytes.joinToString("") { "%02x".format(it) }

    private fun hmac(key: ByteArray, data: ByteArray): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key, "HmacSHA256"))
        return mac.doFinal(data)
    }

    // ---- imzalı satırlar ve video kareleri (sözleşme 3) ------------------------------

    /**
     * Oturum anahtarı: HMAC-SHA256(anahtar, "kasif oturum <köprünün sorusu> <PC'nin sorusu>"). İki taraf da el sıkışmadaki
     * iki soruyu bilir; asıl anahtar gibi ağda dolaşmaz. Her bağlantıda yeni: eski bağlantının imzalı satırı yenisinde
     * işe yaramaz.
     */
    fun sessionKey(key: ByteArray, bridgeNonce: String, pcNonce: String): ByteArray =
        hmac(key, "kasif oturum $bridgeNonce $pcNonce".toByteArray(Charsets.UTF_8))

    /** Satırın imzası: HMAC-SHA256(oturum, "<yön> <sıra> <json>")'un ilk 16 baytı, onaltılık. */
    fun lineTag(session: ByteArray, label: String, number: Long, json: String): String =
        hex(hmac(session, "$label $number $json".toByteArray(Charsets.UTF_8)).copyOf(TAG_BYTES))

    /**
     * İmzalı satır (satır sonu hariç): "<sıra> <imza> <json>". Sıra her yönde 1'den başlar, birer artar. JSON'a
     * dokunulmaz: imza metnin baytları üstündedir, iki dilin JSON yazımı farklı olsa da tutar.
     */
    fun seal(session: ByteArray, label: String, number: Long, json: String): String =
        "$number ${lineTag(session, label, number, json)} $json"

    /**
     * İmzalı satırı açar: sırası beklenen, imzası doğruysa JSON metni; imzasız, sırası atlamış (araya satır sokulmuş ya
     * da eski satır yeniden yollanmış) ya da imzası tutmuyorsa null. Null'da bağlantı kapatılır.
     */
    fun open(session: ByteArray, label: String, expected: Long, line: String): String? {
        val first = line.indexOf(' ')
        val second = if (first > 0) line.indexOf(' ', first + 1) else -1
        if (first <= 0 || second <= first + 1) return null
        val digits = line.substring(0, first)
        if (!digits.all { it in '0'..'9' } || digits.toLongOrNull() != expected) return null
        val json = line.substring(second + 1)
        return if (sameProof(lineTag(session, label, expected, json), line.substring(first + 1, second))) json else null
    }

    /** Video karesinin imzası: HMAC-SHA256(oturum, "video" + başlık + kare)'nin ilk 16 baytı; kareden sonra yollanır. */
    fun videoTag(session: ByteArray, header: ByteArray, payload: ByteArray): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(session, "HmacSHA256"))
        mac.update("video".toByteArray(Charsets.US_ASCII))
        mac.update(header)
        mac.update(payload)
        return mac.doFinal().copyOf(TAG_BYTES)
    }

    private const val HEX_DIGITS = "0123456789abcdef"

    // ---- yalnız yerel ağ (G1) ---------------------------------------------------------

    /**
     * Bağlantı telefonun kendi yerel ağından mı (Wi-Fi ya da hotspot)? Yerel adres özel bir adres olmalı ve karşı taraf
     * aynı alt ağda olmalı. Mobil veri arayüzünün maskesi genellikle /32'dir; oradan gelen bağlantı geçemez.
     * USB de kabul edilir (sahibinin kararı, 2026-12-17): PC'nin `adb forward`ı telefonun içinden bağlanır, iki uç da
     * 127/8'dir. Kimlik doğrulaması her durumda ayrıca gerekir.
     * Adresler IPv4, 4 bayt; prefix: ağ maskesinin bit sayısı (ör. 24).
     */
    fun fromLocalNetwork(local: ByteArray, remote: ByteArray, prefix: Int): Boolean =
        (isPrivate(local) && sameSubnet(local, remote, prefix)) || (isLoopback(local) && isLoopback(remote))

    /** 127.0.0.0/8: telefonun kendi içi (USB'den adb forward ile gelen bağlantı böyle görünür). */
    fun isLoopback(address: ByteArray): Boolean = address.size == 4 && (address[0].toInt() and 0xFF) == 127

    /** RFC 1918 özel IPv4 adresi mi (10/8, 172.16/12, 192.168/16)? Hotspot ve ev ağları bunları kullanır. */
    fun isPrivate(address: ByteArray): Boolean {
        if (address.size != 4) return false
        val a = address[0].toInt() and 0xFF
        val b = address[1].toInt() and 0xFF
        return a == 10 || (a == 172 && b in 16..31) || (a == 192 && b == 168)
    }

    fun sameSubnet(local: ByteArray, remote: ByteArray, prefix: Int): Boolean {
        if (local.size != 4 || remote.size != 4 || prefix !in 1..32) return false
        val mask = (-1L shl (32 - prefix)).toInt()
        return (ByteBuffer.wrap(local).int and mask) == (ByteBuffer.wrap(remote).int and mask)
    }

    // ---- satır okuma (K8) -------------------------------------------------------------

    /**
     * Bir satır okur (UTF-8, satır sonu hariç). Akış satır başında biterse null. maxBytes'ı aşan satır IOException
     * verir: sınırsız bir satır telefonun belleğini doldurabilirdi. input tamponlu olmalı (BufferedInputStream).
     */
    fun readLine(input: InputStream, maxBytes: Int = MAX_LINE_BYTES): String? {
        val line = ByteArrayOutputStream()
        while (true) {
            val b = input.read()
            if (b == -1) return if (line.size() == 0) null else line.toString("UTF-8")
            if (b == '\n'.code) return line.toString("UTF-8")
            if (line.size() >= maxBytes) throw IOException("satır $maxBytes baytı aştı")
            line.write(b)
        }
    }
}
