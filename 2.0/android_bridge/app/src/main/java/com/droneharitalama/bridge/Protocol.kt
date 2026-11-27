package com.droneharitalama.bridge

import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.nio.ByteBuffer
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/**
 * İletişim sözleşmesi, sürüm 2: 2.0/docs/bilesenler/KOPRU.md. PC'deki karşılığı 2.0/src/kasif/protocol.py; iki taraftaki
 * sabitleri, video başlığını ve kimlik kanıtını 2.0/tests/unit/test_protocol.py karşılaştırır.
 *
 * Bu dosyada Android'e bağlı bir şey yok: JVM'de birim testiyle denenir (ProtocolTest.kt).
 */
object Protocol {
    const val VERSION = 2                  // 2: kimlik doğrulama ve video başlığında sıra numarası
    const val CONTROL_PORT = 9000
    const val VIDEO_PORT = 9001

    const val TELEMETRY_PERIOD_MS = 100L   // 10 Hz
    const val STICK_PERIOD_MS = 50L        // 20 Hz (DJI önerisi 5–25 Hz)
    const val STICK_TIMEOUT_MS = 500L      // stick gelmezse hover
    const val RELEASE_TIMEOUT_MS = 1000L   // yer istasyonu koptuktan sonra Virtual Stick kapanır
    const val CLIENT_SILENCE_MS = 1500     // bu süre mesaj gelmezse yer istasyonu kopmuş sayılır (PC 500 ms'de bir ping atar)
    const val AUTH_TIMEOUT_MS = 2000       // PC bu sürede kimliğini kanıtlamazsa bağlantı kapanır
    const val MAX_LINE_BYTES = 65536       // 64 KB; daha uzun satır bozuk sayılır, bağlantı kapanır (K8)
    const val VIDEO_QUEUE_FRAMES = 15      // ~0,5 s; ağ yavaşlarsa kareler bundan fazla bayatlamasın (K3)
    const val KEY_BYTES = 32               // ortak gizli anahtar
    const val NONCE_BYTES = 16             // her bağlantıda yeni, rastgele soru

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
    fun proof(key: ByteArray, label: String, first: String, second: String): String {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(key, "HmacSHA256"))
        return hex(mac.doFinal("kasif $label $first $second".toByteArray(Charsets.UTF_8)))
    }

    /** PC'nin auth mesajı kimliğini kanıtlıyor mu? Alanlar mesajdan olduğu gibi gelir. */
    fun pcProven(key: ByteArray, bridgeNonce: String, type: String, proto: Int, pcNonce: String, mac: String): Boolean =
        type == "auth" && proto == VERSION && isNonce(pcNonce) && sameProof(proof(key, "gs", bridgeNonce, pcNonce), mac)

    /** Kanıtları sabit sürede karşılaştırır: yanıtın süresinden doğru kanıt tahmin edilemesin. */
    fun sameProof(expected: String, received: String): Boolean =
        MessageDigest.isEqual(expected.toByteArray(Charsets.UTF_8), received.toByteArray(Charsets.UTF_8))

    fun hex(bytes: ByteArray): String = bytes.joinToString("") { "%02x".format(it) }

    private const val HEX_DIGITS = "0123456789abcdef"

    // ---- yalnız yerel ağ (G1) ---------------------------------------------------------

    /**
     * Bağlantı telefonun kendi yerel ağından mı (Wi-Fi ya da hotspot)? Yerel adres özel bir adres olmalı ve karşı taraf
     * aynı alt ağda olmalı. Mobil veri arayüzünün maskesi genellikle /32'dir; oradan gelen bağlantı geçemez.
     * Adresler IPv4, 4 bayt; prefix: ağ maskesinin bit sayısı (ör. 24).
     */
    fun fromLocalNetwork(local: ByteArray, remote: ByteArray, prefix: Int): Boolean =
        isPrivate(local) && sameSubnet(local, remote, prefix)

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
