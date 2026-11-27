package com.droneharitalama.bridge

import android.app.Application
import android.content.Context

class BridgeApp : Application() {

    override fun attachBaseContext(base: Context?) {
        super.attachBaseContext(base)
        // MSDK v5 zorunlu: SDK'nın korumalı sınıflarını yükler (DJI örnek uygulamasıyla aynı)
        com.cySdkyc.clx.Helper.install(this)
    }

    override fun onCreate() {
        super.onCreate()
        DroneLink.init(this)
        BridgeServer.start()
        VideoForwarder.start()
    }
}
