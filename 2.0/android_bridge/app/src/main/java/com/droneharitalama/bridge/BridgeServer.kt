package com.droneharitalama.bridge

import android.util.Log
import org.json.JSONException
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.Inet4Address
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.ServerSocket
import java.net.Socket
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference
import kotlin.concurrent.thread

/**
 * Kontrol ve telemetri sunucusu (TCP 9000, satır satır JSON; sözleşme: 2.0/docs/bilesenler/KOPRU.md).
 * - Yalnız telefonun yerel ağından (Wi-Fi ya da hotspot) gelen bağlantı kabul edilir; mobil veriden gelen reddedilir.
 * - Bağlanan önce kimliğini kanıtlar (ortak gizli anahtarla sorgu-yanıt). Kanıtlayamayanın hiçbir mesajı işlenmez ve
 *   tek yer istasyonu yerini tutamaz. Köprü de hello'sunda kendi kanıtını yollar.
 * - Aynı anda tek yer istasyonu: biri bağlıyken kimliğini kanıtlayan ikincisi "meşgul" yanıtı alır.
 * - El sıkışmadan sonra her satır oturum anahtarıyla imzalıdır (sözleşme 3): imzası ya da sırası tutmayan satır
 *   bağlantıyı bitirir. Köprünün yazdığı her satır da imzalanır.
 */
object BridgeServer {
    private const val TAG = "BridgeServer"

    @Volatile var clientAddress: String? = null; private set
    /** Kimliğini kanıtlamış yer istasyonunun adresi; video yalnız ona verilir (G2). */
    @Volatile var clientInet: InetAddress? = null; private set
    @Volatile var messagesIn = 0L; private set
    @Volatile var badLines = 0L; private set   // JSON olmayan satır: atlanır, bağlantı kopmaz (K2)
    @Volatile var refused = 0L; private set    // yerel ağdan gelmeyen ya da kimliğini kanıtlayamayan bağlantı
    @Volatile var badSignatures = 0L; private set  // imzası ya da sırası tutmayan satır: bağlantı kapatıldı
    /** Bağlı yer istasyonunun oturum anahtarı; video kareleri de onunla imzalanır (VideoForwarder). */
    @Volatile var session: ByteArray? = null; private set

    /** El sıkışmanın sonucu: köprünün kanıtı (hello'ya girer) ve oturum anahtarı. */
    private class Proven(val proof: String, val session: ByteArray)

    /** local.properties'teki BRIDGE_KEY. Yoksa ya da bozuksa null: hiçbir bağlantı doğrulanmaz. */
    private val key: ByteArray? = Protocol.parseKey(BuildConfig.BRIDGE_KEY)
    val keyMissing: Boolean get() = key == null

    private val sendLock = Any()
    @Volatile private var client: Socket? = null
    @Volatile private var out: OutputStream? = null
    private val telemetry = Executors.newSingleThreadScheduledExecutor()
    private val writer = Executors.newSingleThreadExecutor()
    /** Yazılmayı bekleyen son telemetri. Bağlantı yavaşlarsa eskisi kuyrukta beklemez; yenisi onun yerine geçer (K6). */
    private val pendingTelemetry = AtomicReference<String?>(null)
    private var sent = 0L  // sendLock altında: bu bağlantıda köprünün yazdığı imzalı satır
    @Volatile private var started = false

    fun start() {
        if (started) return
        started = true
        DroneLink.eventSink = { send(it) }
        thread(name = "bridge-accept", isDaemon = true) { acceptLoop() }
        telemetry.scheduleAtFixedRate({
            try {
                if (client != null) sendTelemetry(DroneLink.telemetryJson())
            } catch (t: Throwable) {
                Log.e(TAG, "telemetri hatası", t)
            }
        }, 0, Protocol.TELEMETRY_PERIOD_MS, TimeUnit.MILLISECONDS)
    }

    /** Bağlantı telefonun yerel ağından ya da USB'den mi (G1)? Yerel adresin ağ maskesi telefonun ağ arayüzünden okunur;
     *  okunamazsa /32 sayılır (yalnız aynı adres; USB'nin 127/8'i maskeye bakmaz). */
    fun fromLocalNetwork(sock: Socket): Boolean {
        val local = sock.localAddress as? Inet4Address ?: return false
        val remote = sock.inetAddress as? Inet4Address ?: return false
        val prefix = runCatching {
            NetworkInterface.getByInetAddress(local)?.interfaceAddresses
                ?.firstOrNull { it.address == local }?.networkPrefixLength
        }.getOrNull()?.toInt() ?: 32
        return Protocol.fromLocalNetwork(local.address, remote.address, prefix)
    }

    private fun acceptLoop() {
        val server = ServerSocket()
        server.reuseAddress = true
        server.bind(InetSocketAddress(Protocol.CONTROL_PORT))
        while (true) {
            val sock = try {
                server.accept()
            } catch (e: Exception) {
                Log.e(TAG, "accept hatası", e)
                continue
            }
            if (!fromLocalNetwork(sock)) {
                refused++
                Log.w(TAG, "yerel ağdan gelmeyen bağlantı reddedildi: ${sock.remoteSocketAddress}")
                runCatching { sock.close() }
                continue
            }
            thread(name = "bridge-session", isDaemon = true) { session(sock) }
        }
    }

    /** Bir bağlantı: önce kimlik, sonra tek yer istasyonu yeri, sonra mesajlar. */
    private fun session(sock: Socket) {
        var claimed = false
        try {
            sock.tcpNoDelay = true
            sock.trafficClass = Protocol.CONTROL_TRAFFIC_CLASS
            sock.soTimeout = Protocol.AUTH_TIMEOUT_MS
            val input = BufferedInputStream(sock.getInputStream())
            val output = sock.getOutputStream()
            val proven = authenticate(input, output) ?: return
            if (!claim(sock, output, proven)) {
                Log.w(TAG, "ikinci yer istasyonu reddedildi: ${sock.remoteSocketAddress}")
                write(output, JSONObject().put("type", "log").put("msg", "meşgul: başka bir yer istasyonu bağlı"))
                return
            }
            claimed = true
            clientInet = sock.inetAddress
            clientAddress = sock.remoteSocketAddress.toString()
            DroneLink.onClientConnected()
            Log.i(TAG, "yer istasyonu bağlandı: $clientAddress")
            // Wi-Fi sessizce düşerse okuma dakikalarca bekler; zaman aşımı kopmayı 1,5 s'de yakalar
            sock.soTimeout = Protocol.CLIENT_SILENCE_MS
            readLoop(input, proven.session)
        } catch (e: Exception) {
            Log.w(TAG, "bağlantı bitti: ${e.message}")
        } finally {
            // Önce kapat: ölü sokete yazarken sendLock'u tutan yazım ancak soket kapanınca çözülür
            runCatching { sock.close() }
            if (claimed) release()
        }
    }

    /**
     * Sorgu-yanıt (G1): köprü rastgele bir soru yollar; PC anahtarla imzalı kanıtını ve kendi sorusunu yollar. PC
     * kanıtlarsa köprünün kendi kanıtını (hello'ya girer) ve oturum anahtarını döndürür; kanıtlayamazsa null.
     */
    private fun authenticate(input: InputStream, output: OutputStream): Proven? {
        val nonce = Protocol.nonce()
        write(output, JSONObject().put("type", "challenge").put("proto", Protocol.VERSION).put("nonce", nonce))
        val reply = runCatching { Protocol.readLine(input)?.let { JSONObject(it) } }.getOrNull()
        val k = key
        val pcNonce = reply?.optString("nonce").orEmpty()
        val proven = k != null && reply != null && Protocol.pcProven(
            k, nonce, reply.optString("type"), reply.optInt("proto"), pcNonce, reply.optString("mac")
        )
        if (k == null || !proven) {
            refused++
            Log.w(TAG, if (k == null) "BRIDGE_KEY yok: kimse doğrulanamaz" else "kimlik doğrulanamadı")
            runCatching { write(output, JSONObject().put("type", "log").put("msg", "kimlik doğrulanamadı")) }
            return null
        }
        return Proven(Protocol.proof(k, "bridge", pcNonce, nonce), Protocol.sessionKey(k, nonce, pcNonce))
    }

    /**
     * Tek yer istasyonu yerini alır ve hello'yu yollar; yer doluysa false. Yer istasyonu ancak hello yazıldıktan sonra
     * görünür olur: telemetri hello'dan önce gidemez.
     */
    private fun claim(sock: Socket, output: OutputStream, proven: Proven): Boolean {
        synchronized(sendLock) {
            if (client != null) return false
            write(
                output,
                JSONObject()
                    .put("type", "hello").put("role", "bridge").put("proto", Protocol.VERSION)
                    .put("drone_id", BuildConfig.DRONE_ID)
                    .put("product", if (DroneLink.productConnected) "DJI_PRODUCT_${DroneLink.productId}" else "NONE")
                    .put("sdk", BuildConfig.MSDK_VERSION)
                    .put("video_port", Protocol.VIDEO_PORT)
                    .put("mac", proven.proof)
            )
            client = sock
            out = output
            session = proven.session
            sent = 0L
        }
        return true
    }

    private fun release() {
        synchronized(sendLock) {
            client = null
            out = null
            session = null
        }
        clientAddress = null
        clientInet = null
        DroneLink.onClientDisconnected()
        Log.i(TAG, "yer istasyonu ayrıldı")
    }

    /** El sıkışmadan sonraki satırlar: her biri imzalı; sıra 1'den başlar. İmza tutmazsa bağlantı kapanır. */
    private fun readLoop(input: InputStream, key: ByteArray) {
        var expected = 1L
        while (true) {
            val line = Protocol.readLine(input) ?: return
            if (line.isBlank()) continue
            val json = Protocol.open(key, Protocol.PC_LABEL, expected, line)
            if (json == null) {
                badSignatures++
                Log.w(TAG, "imzası ya da sırası tutmayan satır ($expected bekleniyordu): bağlantı kapatılıyor")
                return
            }
            expected++
            messagesIn++
            val msg = try {
                JSONObject(json)
            } catch (e: JSONException) {
                badLines++
                send(JSONObject().put("type", "log").put("msg", "satır atlandı: JSON değil"))
                continue
            }
            handle(msg)
        }
    }

    private fun handle(msg: JSONObject) {
        when (msg.optString("type")) {
            "ping" -> send(
                JSONObject().put("type", "pong").put("seq", msg.opt("seq")).put("t_pc", msg.opt("t_pc"))
                    .put("t_bridge", System.currentTimeMillis())
            )
            "stick" -> DroneLink.setStick(
                msg.optDouble("fwd", 0.0), msg.optDouble("right", 0.0),
                msg.optDouble("up", 0.0), msg.optDouble("yaw_rate", 0.0)
            )
            "cmd" -> {
                val id = msg.opt("id")
                val name = msg.optString("name")
                DroneLink.command(name, msg.optJSONObject("args") ?: JSONObject()) { ok, err ->
                    Log.i(TAG, "ack $id $name ok=$ok err=$err")
                    send(JSONObject().put("type", "ack").put("id", id).put("ok", ok).put("err", err ?: JSONObject.NULL))
                }
            }
        }
    }

    private fun line(msg: JSONObject): ByteArray = (msg.toString() + "\n").toByteArray(Charsets.UTF_8)

    /** El sıkışmada ve kilit tutulurken: doğrudan yazar. */
    private fun write(output: OutputStream, msg: JSONObject) {
        output.write(line(msg))
        output.flush()
    }

    /**
     * Yazım tek bir arka plan iş parçacığında yapılır: DJI geri çağrıları (ack'ler) ana iş parçacığında gelir ve
     * Android orada soket yazımını yasaklar (NetworkOnMainThreadException). Ayrıca ölü sokete yazım çağıranı bloklamaz.
     */
    fun send(msg: JSONObject) {
        val json = msg.toString()
        writer.execute { writeToClient(json) }
    }

    /** Telemetri: son değer kazanır. Önceki telemetri henüz yazılmadıysa yenisi onun yerine geçer (K6). */
    private fun sendTelemetry(msg: JSONObject) {
        if (pendingTelemetry.getAndSet(msg.toString()) == null) {
            writer.execute { pendingTelemetry.getAndSet(null)?.let { writeToClient(it) } }
        }
    }

    /** İmzalı satır: sıra numarası yazılış sırasıyla, kilit altında verilir. */
    private fun writeToClient(json: String) {
        synchronized(sendLock) {
            val o = out ?: return
            val key = session ?: return
            sent += 1
            val bytes = (Protocol.seal(key, Protocol.BRIDGE_LABEL, sent, json) + "\n").toByteArray(Charsets.UTF_8)
            try {
                o.write(bytes)
                o.flush()
            } catch (e: Exception) {
                Log.w(TAG, "gönderim hatası: $e")
                runCatching { client?.close() } // oturum iş parçacığı temizliği yapar
            }
        }
    }
}
