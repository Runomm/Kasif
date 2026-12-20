package com.droneharitalama.bridge

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import dji.sdk.keyvalue.value.common.ComponentIndexType
import dji.v5.manager.datacenter.MediaDataCenter
import dji.v5.manager.interfaces.ICameraStreamManager
import java.net.Inet4Address
import java.net.NetworkInterface

class MainActivity : AppCompatActivity() {

    private val handler = Handler(Looper.getMainLooper())
    private lateinit var status: TextView
    private lateinit var battery: TextView

    private val refresh = object : Runnable {
        override fun run() {
            status.text = buildStatus()
            showBattery()
            handler.postDelayed(this, 500)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        status = findViewById(R.id.status)
        battery = findViewById(R.id.battery)

        findViewById<Button>(R.id.btnRelease).setOnClickListener {
            DroneLink.releaseControl("telefondaki buton")
            Toast.makeText(this, "Virtual Stick kapatılıyor, kontrol kumandada", Toast.LENGTH_SHORT).show()
        }

        findViewById<SurfaceView>(R.id.preview).holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(holder: SurfaceHolder) {}
            override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {
                MediaDataCenter.getInstance().cameraStreamManager.putCameraStreamSurface(
                    ComponentIndexType.LEFT_OR_MAIN, holder.surface, width, height,
                    ICameraStreamManager.ScaleType.CENTER_INSIDE
                )
            }

            override fun surfaceDestroyed(holder: SurfaceHolder) {
                MediaDataCenter.getInstance().cameraStreamManager.removeCameraStreamSurface(holder.surface)
            }
        })

        val missing = listOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
            .filter { ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED }
        if (missing.isNotEmpty()) ActivityCompat.requestPermissions(this, missing.toTypedArray(), 1)
    }

    override fun onResume() {
        super.onResume()
        handler.post(refresh)
    }

    override fun onPause() {
        handler.removeCallbacks(refresh)
        super.onPause()
    }

    private fun showBattery() {
        val (percent, seconds) = DroneLink.batteryLeft()
        battery.text = Protocol.batteryText(percent, seconds)
        battery.setTextColor(when {
            percent == null -> Color.LTGRAY
            percent <= Protocol.BATTERY_EMPTY -> Color.rgb(255, 82, 82)
            percent <= Protocol.BATTERY_LOW -> Color.rgb(255, 171, 64)
            else -> Color.WHITE
        })
    }

    private fun localIps(): List<String> = runCatching {
        NetworkInterface.getNetworkInterfaces().toList()
            .filter { it.isUp && !it.isLoopback }
            .flatMap { nif -> nif.inetAddresses.toList().filterIsInstance<Inet4Address>().map { "${it.hostAddress} (${nif.name})" } }
    }.getOrDefault(emptyList())

    /** Telefonun kendisi bir Wi-Fi ağına (istemci olarak) bağlı mı; hotspot vermek bunu değiştirmez. */
    private fun onWifi(): Boolean = getSystemService(ConnectivityManager::class.java).let { manager ->
        manager.getNetworkCapabilities(manager.activeNetwork)?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true
    }

    private fun buildStatus(): String = buildString {
        if (BridgeServer.keyMissing) appendLine("ANAHTAR YOK: local.properties'e BRIDGE_KEY yazılıp yeniden derlenmeli")
        appendLine("TELEFON IP (yer istasyonuna verilecek adres):")
        localIps().ifEmpty { listOf("ağ yok") }.forEach { appendLine("  $it") }
        appendLine("köprü ${BuildConfig.VERSION_NAME}  sözleşme ${Protocol.VERSION}  kontrol :${Protocol.CONTROL_PORT}  video :${Protocol.VIDEO_PORT}")
        if (onWifi()) appendLine("UYARI: telefon bir Wi-Fi ağına bağlı. Uçarken kapat: hotspot onunla aynı kanalı paylaşır, düşebilir.")
        appendLine()
        appendLine("yer istasyonu: ${BridgeServer.clientAddress ?: "bağlı değil"}  (${BridgeServer.messagesIn} mesaj, ${BridgeServer.badLines} atlanan, ${BridgeServer.badSignatures} imzasız)")
        appendLine("video: ${VideoForwarder.clientAddress ?: "bağlı değil"}  ${VideoForwarder.packetsSent} paket, ${VideoForwarder.dropped} taşma")
        appendLine("reddedilen bağlantı: ${BridgeServer.refused} kontrol, ${VideoForwarder.refused} video")
        appendLine("akış: ${VideoForwarder.lastInfo}")
        appendLine()
        append(DroneLink.statusText())
    }
}
