package com.droneharitalama.bridge

import android.util.Log
import dji.sdk.keyvalue.value.common.ComponentIndexType
import dji.v5.manager.datacenter.MediaDataCenter
import dji.v5.manager.interfaces.ICameraStreamManager
import java.io.BufferedOutputStream
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

/**
 * Ham H.264/H.265 akışını (DJI ReceiveStreamListener) TCP 9001 üzerinden çerçeveli olarak PC'ye aktarır.
 * - Video yalnız 9000'de kimliğini kanıtlamış yer istasyonunun adresine verilir; o koparsa video da biter (G2).
 * - Her kareden sonra imzası gelir (sözleşme 3): oturum anahtarıyla, başlık ve kare birlikte. Oturum değişirse (yer
 *   istasyonu yeniden bağlandı) eski video bağlantısı biter; PC yenisini kurar.
 * - DJI geri çağrı iş parçacığını bloklamamak için kuyruk ve ayrı yazıcı kullanılır. Her istemcinin kendi kuyruğu
 *   var: istemci değişirken eski yazıcı yeni istemcinin karesini alamaz (K7).
 * - Kuyruk ~0,5 s'lik kare tutar (K3). Taşarsa gecikme birikmesin diye boşaltılır ve sonraki I-kareye kadar beklenir.
 * - Her kare DJI'dan geliş sırasıyla numaralanır. Atılan kareler numarada boşluk bırakır; PC böylece kaybın köprüde mi
 *   radyoda mı olduğunu ayırır.
 */
object VideoForwarder {
    private const val TAG = "VideoForwarder"
    private val CAMERA = ComponentIndexType.LEFT_OR_MAIN

    private class Packet(val header: ByteArray, val payload: ByteArray)

    /** Bir video istemcisi ve yalnız ona ait kuyruk. */
    private class Client(val sock: Socket) {
        val queue = ArrayBlockingQueue<Packet>(Protocol.VIDEO_QUEUE_FRAMES)
        @Volatile var waitKeyframe = true
    }

    @Volatile var clientAddress: String? = null; private set
    @Volatile var packetsSent = 0L; private set
    @Volatile var dropped = 0L; private set   // kuyruk taşması sayısı
    @Volatile var refused = 0L; private set   // kimliğini kanıtlamış yer istasyonundan gelmeyen bağlantı
    @Volatile var lastInfo: String = "—"; private set

    @Volatile private var client: Client? = null
    @Volatile private var seq = 0             // yalnız DJI'ın geri çağrı iş parçacığı yazar
    @Volatile private var started = false

    private val listener = ICameraStreamManager.ReceiveStreamListener { data, offset, length, info ->
        val number = seq
        seq = (number + 1) and 0xFFFF
        val c = client ?: return@ReceiveStreamListener
        val key = info.isKeyFrame
        if (c.waitKeyframe && !key) return@ReceiveStreamListener
        c.waitKeyframe = false
        val codec = if (info.mimeType.name.contains("265")) Protocol.CODEC_H265 else Protocol.CODEC_H264
        val header = Protocol.videoHeader(
            codec, key, number, info.width, info.height, System.currentTimeMillis(), info.presentationTimeMs, length
        )
        lastInfo = "${info.width}x${info.height} ${info.mimeType.name} ${info.frameRate}fps"
        if (!c.queue.offer(Packet(header, data.copyOfRange(offset, offset + length)))) {
            c.queue.clear()
            dropped++
            c.waitKeyframe = true
        }
    }

    fun start() {
        if (started) return
        started = true
        thread(name = "video-accept", isDaemon = true) { acceptLoop() }
    }

    private fun acceptLoop() {
        val server = ServerSocket()
        server.reuseAddress = true
        server.bind(InetSocketAddress(Protocol.VIDEO_PORT))
        while (true) {
            val sock = try {
                server.accept()
            } catch (e: Exception) {
                continue
            }
            val station = BridgeServer.clientInet
            if (station == null || sock.inetAddress != station) {
                refused++
                Log.w(TAG, "kimliği kanıtlanmamış video bağlantısı reddedildi: ${sock.remoteSocketAddress}")
                runCatching { sock.close() }
                continue
            }
            serve(Client(sock))
        }
    }

    private fun serve(c: Client) {
        thread(name = "video-writer", isDaemon = true) {
            val sock = c.sock
            val streams = MediaDataCenter.getInstance().cameraStreamManager
            val session = BridgeServer.session
            try {
                if (session == null) throw IllegalStateException("oturum yok: yer istasyonu kimliğini kanıtlamadı")
                synchronized(this) {
                    val old = client
                    client = c // dinleyici bundan sonra yalnız bu istemcinin kuyruğuna yazar (K7)
                    runCatching { old?.sock?.close() }
                    // Her yeni istemcide yeniden kaydol: drone kapanıp açılınca DJI eski dinleyiciye veri göndermiyor.
                    // PC 5 s veri alamazsa yeniden bağlanır, böylece kayıt kendiliğinden tazelenir.
                    runCatching { streams.removeReceiveStreamListener(listener) }
                    streams.addReceiveStreamListener(CAMERA, listener)
                }
                clientAddress = sock.remoteSocketAddress.toString()
                Log.i(TAG, "video istemcisi: $clientAddress")
                sock.tcpNoDelay = true
                sock.sendBufferSize = Protocol.VIDEO_BUFFER_BYTES
                val out = BufferedOutputStream(sock.getOutputStream(), 256 * 1024)
                // Yer istasyonu 9000'den koparsa video da biter
                while (client === c && BridgeServer.clientInet == sock.inetAddress && BridgeServer.session === session) {
                    val p = c.queue.poll(1, TimeUnit.SECONDS) ?: continue
                    out.write(p.header)
                    out.write(p.payload)
                    out.write(Protocol.videoTag(session, p.header, p.payload))
                    if (c.queue.isEmpty()) out.flush()
                    packetsSent++
                }
            } catch (e: Exception) {
                Log.w(TAG, "video istemcisi ayrıldı: ${e.message}")
            } finally {
                runCatching { sock.close() }
                synchronized(this) {
                    if (client === c) {
                        client = null
                        clientAddress = null
                        runCatching { streams.removeReceiveStreamListener(listener) }
                    }
                }
            }
        }
    }
}
