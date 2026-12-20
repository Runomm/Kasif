package com.droneharitalama.bridge

import android.content.Context
import android.os.SystemClock
import android.util.Log
import dji.sdk.keyvalue.key.AirLinkKey
import dji.sdk.keyvalue.key.BatteryKey
import dji.sdk.keyvalue.key.CameraKey
import dji.sdk.keyvalue.key.DJIKey
import dji.sdk.keyvalue.key.DJIKeyInfo
import dji.sdk.keyvalue.key.FlightAssistantKey
import dji.sdk.keyvalue.key.FlightControllerKey
import dji.sdk.keyvalue.key.GimbalKey
import dji.sdk.keyvalue.key.RemoteControllerKey
import dji.sdk.keyvalue.value.camera.CameraExposureCompensation
import dji.sdk.keyvalue.value.camera.CameraMode
import dji.sdk.keyvalue.value.camera.CameraStorageInfos
import dji.sdk.keyvalue.value.flightcontroller.IMUCalibrationInfo
import dji.sdk.keyvalue.value.flightcontroller.LowBatteryRTHInfo
import dji.sdk.keyvalue.value.common.Attitude
import dji.sdk.keyvalue.value.common.EmptyMsg
import dji.sdk.keyvalue.value.common.LocationCoordinate2D
import dji.sdk.keyvalue.value.common.LocationCoordinate3D
import dji.sdk.keyvalue.value.common.Velocity3D
import dji.sdk.keyvalue.value.flightcontroller.FCMotorStartFailureError
import dji.sdk.keyvalue.value.flightcontroller.FCUrgentStopMotorMode
import dji.sdk.keyvalue.value.flightcontroller.FlightControlAuthorityChangeReason
import dji.sdk.keyvalue.value.flightcontroller.FlightCoordinateSystem
import dji.sdk.keyvalue.value.flightcontroller.GPSSignalLevel
import dji.sdk.keyvalue.value.flightcontroller.RollPitchControlMode
import dji.sdk.keyvalue.value.flightcontroller.VerticalControlMode
import dji.sdk.keyvalue.value.flightcontroller.VirtualStickFlightControlParam
import dji.sdk.keyvalue.value.flightcontroller.YawControlMode
import dji.sdk.keyvalue.value.gimbal.GimbalAngleRotation
import dji.sdk.keyvalue.value.gimbal.GimbalAngleRotationMode
import dji.sdk.keyvalue.value.gimbal.GimbalCalibrationStatusInfo
import dji.sdk.keyvalue.value.gimbal.GimbalResetType
import dji.v5.common.callback.CommonCallbacks
import dji.v5.common.error.IDJIError
import dji.v5.common.register.DJISDKInitEvent
import dji.v5.et.action
import dji.v5.et.create
import dji.v5.et.listen
import dji.v5.manager.KeyManager
import dji.v5.manager.SDKManager
import dji.v5.manager.aircraft.perception.PerceptionManager
import dji.v5.manager.aircraft.perception.data.ObstacleData
import dji.v5.manager.aircraft.perception.listener.ObstacleDataListener
import dji.v5.manager.aircraft.simulator.InitializationSettings
import dji.v5.manager.aircraft.simulator.SimulatorManager
import dji.v5.manager.aircraft.virtualstick.VirtualStickManager
import dji.v5.manager.aircraft.virtualstick.VirtualStickState
import dji.v5.manager.aircraft.virtualstick.VirtualStickStateListener
import dji.v5.manager.diagnostic.DJIDeviceHealthInfo
import dji.v5.manager.diagnostic.DJIDeviceStatus
import dji.v5.manager.diagnostic.DeviceHealthManager
import dji.v5.manager.diagnostic.DeviceStatusManager
import dji.v5.manager.interfaces.SDKManagerCallback
import dji.v5.network.DJINetworkManager
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledFuture
import java.util.concurrent.TimeUnit

typealias Done = (ok: Boolean, err: String?) -> Unit

/**
 * MSDK v5 sarmalayıcısı: kayıt, bağlantı, telemetri önbelleği, komutlar, Virtual Stick döngüsü ve emniyet.
 * Yer istasyonundan bağımsız emniyet kuralları burada uygulanır (2.0/docs/bilesenler/KOPRU.md, güvenlik davranışı).
 */
object DroneLink {
    private const val TAG = "DroneLink"

    data class Stick(val fwd: Double, val right: Double, val up: Double, val yawRate: Double)
    private const val STICK_FULL = 660.0  // MSDK'nın çubuk ölçeği: tam itiş
    private val ZERO = Stick(0.0, 0.0, 0.0, 0.0)

    // DJI: VELOCITY + BODY modunda roll -> gövde X (ileri), pitch -> gövde Y (sağ).
    // T4 simülatör testinde doğrulanacak; ters çıkarsa yalnızca bu işaretler/eşleme değiştirilir.
    private const val SIGN_FWD = 1.0
    private const val SIGN_RIGHT = 1.0

    // ---- durum (UI ve telemetri okur) -------------------------------------------------
    @Volatile var sdkInitDone = false; private set
    @Volatile var registered = false; private set
    @Volatile var registerError: String? = null; private set
    @Volatile var productConnected = false; private set
    @Volatile var productId: Int = -1; private set
    @Volatile var lastCommand: String = "—"; private set

    /** DJI'dan gelen bir değer ve köprüye vardığı an (ms, telefon saati); ikisi tek parça, yarışta karışmasın.
     *  K1: tutum ve gimbal açısı bu anla yollanır. Telemetri saniyede 10 kez, o anki son değerle kurulur; değer
     *  mesajın anından 0–100 ms eski olabilir ve bu bayatlık seanstan seansa değişiyordu (2026-11-27 masa testleri). */
    private class Stamped<T>(val value: T, val at: Long)

    @Volatile private var attitude: Stamped<Attitude>? = null
    @Volatile private var velocity: Velocity3D? = null
    @Volatile private var altitude: Double? = null
    @Volatile private var ultrasonicDm: Int? = null
    @Volatile private var ultrasonicUsed: Boolean? = null
    @Volatile private var location: LocationCoordinate3D? = null
    @Volatile private var satellites: Int? = null
    @Volatile private var flying: Boolean? = null
    @Volatile private var motorsOn: Boolean? = null
    @Volatile private var flightMode: String? = null
    @Volatile private var battery: Int? = null
    @Volatile private var gimbal: Stamped<Attitude>? = null
    @Volatile private var landConfirmNeeded: Boolean? = null  // DJI iniş koruması: ~0,5 m'de onay bekler
    @Volatile private var gpsLevel: GPSSignalLevel? = null
    @Volatile private var cameraMode: CameraMode? = null
    @Volatile private var recording: Boolean? = null
    @Volatile private var recordingSec: Int? = null
    @Volatile private var urgentStopMode: FCUrgentStopMotorMode? = null  // DJI Fly "Acil Pervane Durdurma"
    @Volatile private var downVisionMm: Int? = null                      // aşağı bakan görüş: zemine mesafe (mm)
    // Kumanda çubukları (MSDK: −660…660) ve DJI'ın konum kaynağı: zincirin hız ve yatay denetimleri (Faz 6g)
    @Volatile private var stickLeftH: Int? = null
    @Volatile private var stickLeftV: Int? = null
    @Volatile private var stickRightH: Int? = null
    @Volatile private var stickRightV: Int? = null
    @Volatile private var positioning: String? = null                    // GPS, MVO (görüş), RTK, NONE, UNKNOWN
    @Volatile private var visionUsed: Boolean? = null                    // görüşle konum tutma kullanılıyor mu
    @Volatile private var healthInfos: List<DJIDeviceHealthInfo> = emptyList()
    @Volatile var vsState: VirtualStickState? = null; private set

    /** Yalnızca gösterilen ayar/durum değerleri: telemetri adı -> son değer (null gelirse silinir). */
    private val shown = ConcurrentHashMap<String, Any>()

    /** BridgeServer bağlanınca ayarlar: olayları yer istasyonuna iletir. */
    @Volatile var eventSink: ((JSONObject) -> Unit)? = null

    // ---- Virtual Stick döngüsü ---------------------------------------------------------
    private val exec = Executors.newSingleThreadScheduledExecutor()
    private var vsTask: ScheduledFuture<*>? = null
    @Volatile private var stick = ZERO
    @Volatile private var lastStickAt = 0L
    @Volatile private var watchdogHover = false
    @Volatile private var clientConnected = false
    @Volatile private var clientGoneAt = 0L

    fun init(context: Context) {
        SDKManager.getInstance().init(context, object : SDKManagerCallback {
            override fun onRegisterSuccess() {
                registered = true
                registerError = null
                Log.i(TAG, "MSDK kaydı başarılı")
                startListening()
            }

            override fun onRegisterFailure(error: IDJIError) {
                registered = false
                registerError = error.toString()
                Log.e(TAG, "MSDK kaydı başarısız: $error")
            }

            override fun onProductConnect(productId: Int) {
                this@DroneLink.productId = productId
                productConnected = true
                event("product", JSONObject().put("connected", true).put("id", productId))
            }

            override fun onProductDisconnect(productId: Int) {
                productConnected = false
                stopVsLoop()
                event("product", JSONObject().put("connected", false).put("id", productId))
            }

            override fun onProductChanged(productId: Int) {
                this@DroneLink.productId = productId
            }

            override fun onInitProcess(event: DJISDKInitEvent, totalProcess: Int) {
                if (event == DJISDKInitEvent.INITIALIZE_COMPLETE) {
                    sdkInitDone = true
                    SDKManager.getInstance().registerApp()
                }
            }

            override fun onDatabaseDownloadProgress(current: Long, total: Long) {}
        })
        // İlk kayıt internet ister; ağ sonradan gelirse yeniden dene
        DJINetworkManager.getInstance().addNetworkStatusListener { available ->
            if (sdkInitDone && available && !SDKManager.getInstance().isRegistered) {
                SDKManager.getInstance().registerApp()
            }
        }
    }

    private fun startListening() {
        FlightControllerKey.KeyConnection.create().listen(this) { productConnected = it == true }
        FlightControllerKey.KeyAircraftAttitude.create().listen(this) { attitude = it?.let { v -> Stamped(v, System.currentTimeMillis()) } }
        FlightControllerKey.KeyAircraftVelocity.create().listen(this) { velocity = it }
        FlightControllerKey.KeyAltitude.create().listen(this) { altitude = it }
        FlightControllerKey.KeyUltrasonicHeight.create().listen(this) { ultrasonicDm = it }
        FlightControllerKey.KeyIsUltrasonicUsed.create().listen(this) { ultrasonicUsed = it }
        FlightControllerKey.KeyAircraftLocation3D.create().listen(this) { location = it }
        FlightControllerKey.KeyGPSSatelliteCount.create().listen(this) { satellites = it }
        FlightControllerKey.KeyIsFlying.create().listen(this) { flying = it }
        FlightControllerKey.KeyAreMotorsOn.create().listen(this) { motorsOn = it }
        FlightControllerKey.KeyFlightModeString.create().listen(this) { flightMode = it }
        BatteryKey.KeyChargeRemainingInPercent.create().listen(this) { battery = it }
        GimbalKey.KeyGimbalAttitude.create().listen(this) { gimbal = it?.let { v -> Stamped(v, System.currentTimeMillis()) } }
        FlightControllerKey.KeyIsLandingConfirmationNeeded.create().listen(this) {
            if (it == true && landConfirmNeeded != true) event("land_confirm", JSONObject())
            landConfirmNeeded = it
        }
        FlightControllerKey.KeyGPSSignalLevel.create().listen(this) { gpsLevel = it }
        RemoteControllerKey.KeyStickLeftHorizontal.create().listen(this) { stickLeftH = it }
        RemoteControllerKey.KeyStickLeftVertical.create().listen(this) { stickLeftV = it }
        RemoteControllerKey.KeyStickRightHorizontal.create().listen(this) { stickRightH = it }
        RemoteControllerKey.KeyStickRightVertical.create().listen(this) { stickRightV = it }
        FlightControllerKey.KeyPositioningDataSource.create().listen(this) { positioning = it?.name }
        FlightControllerKey.KeyIsVisionSensorUsed.create().listen(this) { visionUsed = it }
        FlightControllerKey.KeyFCUrgentStopMotorMode.create().listen(this) { urgentStopMode = it }
        CameraKey.KeyCameraMode.create().listen(this) { cameraMode = it }
        CameraKey.KeyIsRecording.create().listen(this) { recording = it }
        CameraKey.KeyRecordingTime.create().listen(this) { recordingSec = it }
        FlightControllerKey.KeyMotorStopReason.create().listen(this) { failure("motor_stop", it) }

        // sinyal kaybı, eve dönüş, düşük batarya
        show("failsafe", FlightControllerKey.KeyFailsafeAction.create())
        show("rth_state", FlightControllerKey.KeyGoHomeStatus.create())
        show("rth_height", FlightControllerKey.KeyGoHomeHeight.create())
        show("rth_reason", FlightControllerKey.KeyAutoRTHReason.create())
        show("home_set", FlightControllerKey.KeyIsHomeLocationSet.create())
        show("home", FlightControllerKey.KeyHomeLocation.create())
        show("lowbat", FlightControllerKey.KeyLowBatteryRTHInfo.create())
        show("bat_warn", FlightControllerKey.KeyLowBatteryWarningThreshold.create())
        show("bat_serious", FlightControllerKey.KeySeriousLowBatteryWarningThreshold.create())
        show("is_low", FlightControllerKey.KeyIsLowBatteryWarning.create())
        show("is_serious", FlightControllerKey.KeyIsSeriousLowBatteryWarning.create())
        show("flight_s", FlightControllerKey.KeyFlightTimeInSeconds.create())
        // sınırlar, görüş konumlama, alt sensörler
        show("lim_h", FlightControllerKey.KeyHeightLimit.create())
        show("lim_d", FlightControllerKey.KeyDistanceLimit.create())
        show("lim_d_on", FlightControllerKey.KeyDistanceLimitEnabled.create())
        show("near_h", FlightControllerKey.KeyIsNearHeightLimit.create())
        show("near_d", FlightControllerKey.KeyIsNearDistanceLimit.create())
        show("novice", FlightControllerKey.KeyNoviceModeEnabled.create())
        show("rc_mode", FlightControllerKey.KeyRemoteControllerFlightMode.create())
        show("vps", FlightAssistantKey.KeyVisionPositioningEnabled.create())
        show("tof_err", FlightControllerKey.KeyUltrasonicHasError.create())
        runCatching {
            PerceptionManager.getInstance().addObstacleDataListener(object : ObstacleDataListener {
                override fun onUpdate(data: ObstacleData) {
                    downVisionMm = data.downwardObstacleDistance
                }
            })
        }.onFailure { Log.w(TAG, "aşağı görüş mesafesi dinlenemedi: $it") }
        // uçuş öncesi kontroller
        show("compass_err", FlightControllerKey.KeyCompassHasError.create())
        show("imu_warm", FlightControllerKey.KeyIsIMUWarmingUp.create())
        show("wind", FlightControllerKey.KeyWindWarning.create())
        show("wind_dm", FlightControllerKey.KeyWindSpeed.create())
        show("bat_temp", BatteryKey.KeyBatteryTemperature.create())
        show("cells_mv", BatteryKey.KeyCellVoltages.create())
        show("cell_bad", BatteryKey.KeyIsCellDamaged.create())
        show("cell_low", BatteryKey.KeyIsLowCellVoltageDetected.create())
        show("discharges", BatteryKey.KeyNumberOfDischarges.create())
        show("link_up", AirLinkKey.KeyUpLinkQuality.create())
        show("link_down", AirLinkKey.KeyDownLinkQuality.create())
        show("cam_hot", CameraKey.KeyCameraIsOverHeating.create())
        // kalibrasyon durumları (DJI Fly gibi adım adım yönlendirme için)
        show("compass_cal", FlightControllerKey.KeyCompassCalibrationStatus.create())
        show("imu_cal", FlightControllerKey.KeyIMUCalibrationInfo.create())
        show("gimbal_cal", GimbalKey.KeyGimbalCalibrationStatus.create())
        // bip ve kamera
        show("beep", FlightControllerKey.KeyESCBeepEnabled.create())
        show("ae_lock", CameraKey.KeyAELockEnabled.create())
        show("ev", CameraKey.KeyExposureCompensation.create())
        show("storage", CameraKey.KeyCameraStorageInfos.create())

        DeviceHealthManager.getInstance().addDJIDeviceHealthInfoChangeListener { infos ->
            val list = infos ?: emptyList()
            val known = healthInfos.map { it.informationCode() }.toSet()
            healthInfos = list
            val fresh = list.filter { it.informationCode() !in known }
            if (fresh.isNotEmpty()) event("hms", JSONObject().put("items", hmsJson(fresh)))
        }

        DeviceStatusManager.getInstance().addDJIDeviceStatusChangeListener { _, to ->
            Log.i(TAG, "durum: ${to.name} ${to.description()}")
            event("status", statusJson(to))
        }
        // Kalkış/motor reddinin nedeni, ör. IMU_WARMING_UP, NOVICE_PROTECTED, NOT_ACTIVATED, IN_NO_FLY_ZONE
        FlightControllerKey.KeyTakeoffFailureError.create().listen(this) { failure("takeoff_fail", it) }
        FlightControllerKey.KeyMotorStartFailureError.create().listen(this) { failure("motor_fail", it) }

        VirtualStickManager.getInstance().setVirtualStickStateListener(object : VirtualStickStateListener {
            override fun onVirtualStickStateUpdate(stickState: VirtualStickState) {
                vsState = stickState
                if (!stickState.isVirtualStickEnable) stopVsLoop()
                event("vs_state", vsJson())
            }

            override fun onChangeReasonUpdate(reason: FlightControlAuthorityChangeReason) {
                event("authority", JSONObject().put("reason", reason.name))
            }
        })
    }

    // ---- telemetri ---------------------------------------------------------------------
    private fun num(v: Double?): Any = if (v == null || v.isNaN() || v.isInfinite()) JSONObject.NULL else v
    private fun arr(vararg v: Double?): JSONArray = JSONArray().apply { v.forEach { put(num(it)) } }

    private fun <T> show(name: String, key: DJIKey<T>) =
        key.listen(this) { v -> if (v == null) shown.remove(name) else shown[name] = v as Any }

    /**
     * shown'daki değer JSON'da: enum -> adı, Double -> NaN'sız, yoksa null.
     * Adı "opt" OLMAMALI: JSONObject().apply {} içinde JSONObject.opt() önce seçilir, null döner ve alan kaybolur.
     */
    private fun shownJson(name: String): Any = when (val v = shown[name]) {
        null -> JSONObject.NULL
        is Enum<*> -> v.name
        is Double -> num(v)
        else -> v
    }

    private fun hmsJson(infos: List<DJIDeviceHealthInfo>): JSONArray = JSONArray().apply {
        infos.take(10).forEach {
            put(JSONObject().put("code", it.informationCode()).put("level", it.warningLevel()?.name ?: "UNKNOWN")
                .put("text", it.title() ?: it.description() ?: ""))
        }
    }

    private fun vsJson(): JSONObject {
        val s = vsState
        return JSONObject()
            .put("on", s?.isVirtualStickEnable ?: false)
            .put("adv", s?.isVirtualStickAdvancedModeEnabled ?: false)
            .put("auth", s?.currentFlightControlAuthorityOwner?.name ?: "UNKNOWN")
    }

    /** DJI Fly'daki durum çubuğu: kalkışa hazır mı, değilse neden. */
    private fun currentStatus(): DJIDeviceStatus? =
        runCatching { DeviceStatusManager.getInstance().currentDJIDeviceStatus }.getOrNull()

    private fun statusJson(s: DJIDeviceStatus): JSONObject =
        JSONObject().put("name", s.name).put("level", s.warningLevel().name).put("text", s.description())

    private fun failure(name: String, e: FCMotorStartFailureError?) {
        if (e == null || e == FCMotorStartFailureError.NONE) return
        Log.w(TAG, "$name: $e")
        event(name, JSONObject().put("reason", e.name))
    }

    fun telemetryJson(): JSONObject = JSONObject().apply {
        put("type", "telem")
        put("t", System.currentTimeMillis())
        put("connected", productConnected)
        attitude?.let { put("att", arr(it.value.roll, it.value.pitch, it.value.yaw)).put("att_t", it.at) }
        velocity?.let { put("vel", arr(it.x, it.y, it.z)) }
        put("alt", num(altitude))
        put("tof", ultrasonicDm?.takeIf { ultrasonicUsed == true }?.let { it / 10.0 } ?: JSONObject.NULL)
        // DJI motorlar kapalıyken "kullanılmıyor" diyor; elde taşınan kayıtta ölçek için ham değer de gitsin
        put("tof_raw", ultrasonicDm?.takeIf { it > 0 }?.let { it / 10.0 } ?: JSONObject.NULL)
        val loc = location
        val sats = satellites
        put("gps", if (loc != null && sats != null && sats > 0) arr(loc.latitude, loc.longitude, sats.toDouble()) else JSONObject.NULL)
        put("sats", sats ?: JSONObject.NULL)  // DJI Fly gibi: konum kilidi yokken de uydu sayısı görünsün
        put("bat", battery ?: JSONObject.NULL)
        put("flying", flying ?: JSONObject.NULL)
        put("motors", motorsOn ?: JSONObject.NULL)
        put("mode", flightMode ?: JSONObject.NULL)
        gimbal?.let { put("gimbal", arr(it.value.roll, it.value.pitch, it.value.yaw)).put("gimbal_t", it.at) }
        put("vs", vsJson())
        put("status", currentStatus()?.let { statusJson(it) } ?: JSONObject.NULL)
        put("land_confirm", landConfirmNeeded == true)
        put("sim", runCatching { SimulatorManager.getInstance().isSimulatorEnabled }.getOrDefault(false))
        // LEVEL_0..LEVEL_5 (ve LEVEL_10) -> sayı; LEVEL_NONE / UNKNOWN -> null
        put("gps_level", gpsLevel?.name?.removePrefix("LEVEL_")?.toIntOrNull() ?: JSONObject.NULL)
        // kumanda çubukları −1…1: sol yatay, sol dikey, sağ yatay, sağ dikey (Mod 2'de sağ çubuk yatay hareket). DJI bir
        // çubuğu ilk kez oynayınca bildirebilir: gelmemiş olan 0 sayılır, biri öbürlerini gizlemesin. Hiçbiri gelmediyse
        // null: PC otopilotu ve klavyeyi başlatmaz (pilotun devralması görülmezdi)
        val rc = sticks()
        put("rc", if (rc.any { it != null }) arr(*rc.map { it ?: 0.0 }.toTypedArray()) else JSONObject.NULL)
        put("pos_src", positioning ?: JSONObject.NULL)
        put("vision", visionUsed ?: JSONObject.NULL)
        val storage = (shown["storage"] as? CameraStorageInfos)?.currentCameraStorageInfo
        put("cam", JSONObject()
            .put("mode", cameraMode?.name ?: JSONObject.NULL)
            .put("rec", recording == true)
            .put("rec_s", recordingSec ?: JSONObject.NULL)
            .put("ae_lock", shownJson("ae_lock"))
            .put("ev", shownJson("ev"))
            .put("hot", shownJson("cam_hot"))
            .put("sd_left_mb", storage?.storageLeftCapacity ?: JSONObject.NULL)
            .put("sd_video_s", storage?.availableVideoDuration ?: JSONObject.NULL))
        put("estop", JSONObject()
            .put("rc_mode", urgentStopMode?.name ?: JSONObject.NULL))

        put("tof_err", shownJson("tof_err"))
        put("down_vis", downVisionMm?.takeIf { it > 0 }?.let { it / 1000.0 } ?: JSONObject.NULL)  // DJI UX: mm
        put("failsafe", shownJson("failsafe"))
        val home = shown["home"] as? LocationCoordinate2D
        put("rth", JSONObject()
            .put("state", shownJson("rth_state"))
            .put("height", shownJson("rth_height"))
            .put("reason", shownJson("rth_reason"))
            .put("home", if (shown["home_set"] == true && home != null) arr(home.latitude, home.longitude) else JSONObject.NULL))
        val lowBat = shown["lowbat"] as? LowBatteryRTHInfo
        put("lowbat", JSONObject()
            .put("state", lowBat?.lowBatteryRTHStatus?.name ?: JSONObject.NULL)
            .put("countdown", lowBat?.smartRTHCountdown ?: JSONObject.NULL)
            .put("need_home", lowBat?.batteryPercentNeededToGoHome ?: JSONObject.NULL)
            .put("need_land", lowBat?.batteryPercentNeededToLand ?: JSONObject.NULL)
            .put("remaining_s", lowBat?.remainingFlightTime ?: JSONObject.NULL)
            .put("home_s", lowBat?.timeNeededToGoHome ?: JSONObject.NULL)
            .put("warn", shownJson("bat_warn"))
            .put("serious", shownJson("bat_serious"))
            .put("is_low", shown["is_low"] == true)
            .put("is_serious", shown["is_serious"] == true))
        put("limits", JSONObject()
            .put("height", shownJson("lim_h"))
            .put("dist", shownJson("lim_d"))
            .put("dist_on", shownJson("lim_d_on"))
            .put("near_h", shown["near_h"] == true)
            .put("near_d", shown["near_d"] == true)
            .put("novice", shownJson("novice")))
        put("rc_mode", shownJson("rc_mode"))
        put("vps", shownJson("vps"))
        put("flight_s", shownJson("flight_s"))
        put("pre", JSONObject()
            .put("compass_err", shownJson("compass_err"))
            .put("imu_warm", shownJson("imu_warm"))
            .put("wind", shownJson("wind"))
            .put("wind_ms", (shown["wind_dm"] as? Int)?.let { it / 10.0 } ?: JSONObject.NULL)  // DJI UX: dm/s
            .put("bat_temp", shownJson("bat_temp"))
            .put("cells_mv", (shown["cells_mv"] as? List<*>)?.let { JSONArray(it) } ?: JSONObject.NULL)
            .put("cell_bad", shownJson("cell_bad"))
            .put("cell_low", shownJson("cell_low"))
            .put("discharges", shownJson("discharges"))
            .put("link_up", shownJson("link_up"))
            .put("link_down", shownJson("link_down")))
        put("beep", shownJson("beep"))
        val imuCal = shown["imu_cal"] as? IMUCalibrationInfo
        val gimbalCal = shown["gimbal_cal"] as? GimbalCalibrationStatusInfo
        put("calib", JSONObject()
            .put("compass", shownJson("compass_cal"))
            .put("imu", imuCal?.calibrationState?.name ?: JSONObject.NULL)
            .put("imu_progress", imuCal?.calibrationProgress ?: JSONObject.NULL)
            .put("imu_todo", imuCal?.orientationsToCalibrate?.let { l -> JSONArray(l.map { it.name }) } ?: JSONObject.NULL)
            .put("gimbal", gimbalCal?.status?.name ?: JSONObject.NULL)
            .put("gimbal_progress", gimbalCal?.progress ?: JSONObject.NULL))
        put("hms", hmsJson(healthInfos))
    }

    /** Drone'un kalan pili (%) ve DJI'ın tahmin ettiği kalan uçuş süresi (s); bilinmiyorsa null. */
    fun batteryLeft(): Pair<Int?, Int?> =
        (if (productConnected) battery else null) to (shown["lowbat"] as? LowBatteryRTHInfo)?.remainingFlightTime

    fun statusText(): String {
        val a = attitude?.value
        val v = velocity
        return buildString {
            appendLine("SDK init: $sdkInitDone  kayıt: $registered")
            registerError?.let { appendLine("kayıt hatası: $it") }
            appendLine("drone: ${if (productConnected) "BAĞLI (id $productId)" else "bağlı değil"}")
            appendLine("durum: ${currentStatus()?.let { "${it.name} — ${it.description()}" } ?: "—"}")
            appendLine("bat: ${battery ?: "—"}%  uçuşta: ${flying ?: "—"}  mod: ${flightMode ?: "—"}")
            appendLine("alt: ${altitude?.let { "%.2f".format(it) } ?: "—"} m  uydu: ${satellites ?: "—"}")
            if (a != null) appendLine("r/p/y: %.1f %.1f %.1f".format(a.roll, a.pitch, a.yaw))
            if (v != null) appendLine("v NED: %.2f %.2f %.2f".format(v.x, v.y, v.z))
            val s = vsState
            appendLine("VirtualStick: ${s?.isVirtualStickEnable ?: false} adv=${s?.isVirtualStickAdvancedModeEnabled ?: false} yetki=${s?.currentFlightControlAuthorityOwner ?: "?"}")
            appendLine("son komut: $lastCommand")
        }
    }

    private fun event(name: String, data: JSONObject) {
        eventSink?.invoke(
            JSONObject().put("type", "event").put("name", name).put("t", System.currentTimeMillis()).put("data", data)
        )
    }

    // ---- yer istasyonu bağlantısı ------------------------------------------------------
    fun onClientConnected() {
        clientConnected = true
        clientGoneAt = 0L
    }

    fun onClientDisconnected() {
        clientConnected = false
        clientGoneAt = SystemClock.elapsedRealtime()
        stick = ZERO
    }

    fun setStick(fwd: Double, right: Double, up: Double, yawRate: Double) {
        stick = Stick(
            Protocol.clamp(fwd, Protocol.MAX_HORIZONTAL_MPS),
            Protocol.clamp(right, Protocol.MAX_HORIZONTAL_MPS),
            Protocol.clamp(up, Protocol.MAX_VERTICAL_MPS),
            Protocol.clamp(yawRate, Protocol.MAX_YAW_RATE_DPS),
        )
        lastStickAt = SystemClock.elapsedRealtime()
        watchdogHover = false
    }

    // ---- komutlar ----------------------------------------------------------------------
    private fun cb(done: Done) = object : CommonCallbacks.CompletionCallback {
        override fun onSuccess() = done(true, null)
        override fun onFailure(error: IDJIError) = done(false, error.toString())
    }

    private fun actionDone(done: Done): Pair<(EmptyMsg) -> Unit, (IDJIError) -> Unit> =
        Pair({ _: EmptyMsg -> done(true, null) }, { e: IDJIError -> done(false, e.toString()) })

    fun command(name: String, args: JSONObject, done: Done) {
        lastCommand = name
        Log.i(TAG, "komut: $name $args")
        when (name) {
            "takeoff" -> actionDone(done).let { (ok, err) -> FlightControllerKey.KeyStartTakeoff.create().action(ok, err) }
            "land" -> actionDone(done).let { (ok, err) -> FlightControllerKey.KeyStartAutoLanding.create().action(ok, err) }
            "land_confirm" -> actionDone(done).let { (ok, err) -> FlightControllerKey.KeyConfirmLanding.create().action(ok, err) }
            "rth" -> actionDone(done).let { (ok, err) -> FlightControllerKey.KeyStartGoHome.create().action(ok, err) }
            "vs_enable" -> enableVirtualStick(done)
            "vs_disable" -> disableVirtualStick(done)
            "stop" -> {
                stick = ZERO
                done(true, null)
            }
            "gimbal" -> rotateGimbal(args.optDouble("pitch", -90.0), done)
            "photo" -> takePhoto(done)
            "sim_on" -> {
                val loc = LocationCoordinate2D(args.optDouble("lat", 41.0082), args.optDouble("lon", 28.9784))
                SimulatorManager.getInstance().enableSimulator(InitializationSettings.createInstance(loc, 12), cb(done))
            }
            "sim_off" -> SimulatorManager.getInstance().disableSimulator(cb(done))
            // DJI'ın zayıf GPS / karanlıkta kalkış kilidi (DJI Fly'daki "Unlock"). false = kilit kalkar; yer istasyonu onay ister.
            "nogps_lock" -> KeyManager.getInstance().setValue(
                FlightControllerKey.KeyDarkNoGpsLockEnable.create(), args.optBoolean("enabled", true), cb(done)
            )
            "urgent_stop_mode" -> setChoice(FlightControllerKey.KeyFCUrgentStopMotorMode, Protocol.URGENT_STOP_MODES, args.optString("mode"), done)
            "failsafe_action" -> setChoice(FlightControllerKey.KeyFailsafeAction, Protocol.FAILSAFE_ACTIONS, args.optString("action"), done)
            "rth_cancel" -> actionDone(done).let { (ok, err) -> FlightControllerKey.KeyStopGoHome.create().action(ok, err) }
            // Akıllı RTH geri sayımı: true = şimdi eve dön, false = iptal (anlamı sahada doğrulanacak)
            "lowbat_rth" -> FlightControllerKey.KeyLowBatteryRTHConfirm.create().action(
                args.optBoolean("go", true), { _: EmptyMsg -> done(true, null) }, { e: IDJIError -> done(false, e.toString()) }
            )
            "beep" -> KeyManager.getInstance().setValue(FlightControllerKey.KeyESCBeepEnabled.create(), args.optBoolean("on", false), cb(done))
            "calib" -> calibrate(args.optString("what"), args.optString("action", "start"), done)
            "ae_lock" -> KeyManager.getInstance().setValue(CameraKey.KeyAELockEnabled.create(), args.optBoolean("on", false), cb(done))
            "ev" -> setChoice(CameraKey.KeyExposureCompensation, EV_NAMES, args.optString("value"), done)
            "camera_mode" -> setCameraMode(args.optString("mode"), done)
            "record" -> record(args.optBoolean("on", false), done)
            "gimbal_reset" -> GimbalKey.KeyGimbalReset.create().action(
                GimbalResetType.RECENTER, { _: EmptyMsg -> done(true, null) }, { e: IDJIError -> done(false, e.toString()) }
            )
            else -> done(false, "bilinmeyen komut: $name")
        }
    }

    private val EV_NAMES = CameraExposureCompensation.values()
        .filter { it != CameraExposureCompensation.FIXED && it != CameraExposureCompensation.UNKNOWN }.map { it.name }

    /** İzin verilen adlardan birini (Protocol listeleri) DJI değerine çevirip ayarlar; listede yoksa reddeder. */
    private inline fun <reified T : Enum<T>> setChoice(key: DJIKeyInfo<T>, allowed: List<String>, name: String, noinline done: Done) {
        if (name !in allowed) return done(false, "geçersiz değer: $name (${allowed.joinToString(" | ")})")
        KeyManager.getInstance().setValue(key.create(), enumValueOf<T>(name), cb(done))
    }

    /** Pusula / IMU / gimbal kalibrasyonu: yalnızca yerde ve motorlar kapalıyken. Pusula sürerken tekrar başlatılmaz. */
    private fun calibrate(what: String, action: String, done: Done) {
        if (flying != false || motorsOn != false) return done(false, "kalibrasyon yalnızca yerde ve motorlar kapalıyken")
        val compass = (shown["compass_cal"] as? Enum<*>)?.name
        if (what == "compass" && action == "start" && compass in setOf("HORIZONTAL", "VERTICAL")) {
            return done(false, "pusula kalibrasyonu zaten sürüyor ($compass): drone'u çevirin ya da durdurun")
        }
        val (ok, err) = actionDone(done)
        when ("$what:$action") {
            "compass:start" -> FlightControllerKey.KeyStartCompassCalibration.create().action(ok, err)
            "compass:stop" -> FlightControllerKey.KeyStopCompassCalibration.create().action(ok, err)
            "imu:start" -> FlightControllerKey.KeyStartIMUCalibration.create().action(ok, err)
            "gimbal:start" -> GimbalKey.KeyGimbalCalibrate.create().action(ok, err)
            else -> done(false, "geçersiz kalibrasyon: $what/$action (compass start|stop, imu start, gimbal start)")
        }
    }

    private fun setCameraMode(name: String, done: Done) {
        val mode = when (name) {
            "photo" -> CameraMode.PHOTO_NORMAL
            "video" -> CameraMode.VIDEO_NORMAL
            else -> return done(false, "geçersiz kamera modu: $name (photo | video)")
        }
        if (recording == true) return done(false, "kayıt sürüyor: önce kaydı durdurun")
        KeyManager.getInstance().setValue(CameraKey.KeyCameraMode.create(), mode, cb(done))
    }

    /** Drone'un kendi kaydı (SD kart). PC'deki oturum kaydından (Recorder) ayrıdır. */
    private fun record(on: Boolean, done: Done) {
        if (!on) {
            actionDone(done).let { (ok, err) -> CameraKey.KeyStopRecord.create().action(ok, err) }
            return
        }
        KeyManager.getInstance().setValue(CameraKey.KeyCameraMode.create(), CameraMode.VIDEO_NORMAL, object : CommonCallbacks.CompletionCallback {
            override fun onSuccess() = actionDone(done).let { (ok, err) -> CameraKey.KeyStartRecord.create().action(ok, err) }

            override fun onFailure(error: IDJIError) = done(false, error.toString())
        })
    }

    private fun enableVirtualStick(done: Done) {
        VirtualStickManager.getInstance().enableVirtualStick(object : CommonCallbacks.CompletionCallback {
            override fun onSuccess() {
                VirtualStickManager.getInstance().setVirtualStickAdvancedModeEnabled(true)
                stick = ZERO
                lastStickAt = SystemClock.elapsedRealtime()
                startVsLoop()
                done(true, null)
            }

            override fun onFailure(error: IDJIError) = done(false, error.toString())
        })
    }

    private fun disableVirtualStick(done: Done) {
        stopVsLoop()
        stick = ZERO
        VirtualStickManager.getInstance().setVirtualStickAdvancedModeEnabled(false)
        VirtualStickManager.getInstance().disableVirtualStick(cb(done))
    }

    /** Telefondaki kırmızı buton ve watchdog: hover + kontrolü kumandaya ver. */
    fun releaseControl(reason: String) {
        stick = ZERO
        runCatching { VirtualStickManager.getInstance().sendVirtualStickAdvancedParam(toParam(ZERO)) }
        disableVirtualStick { ok, err -> Log.i(TAG, "kontrol bırakıldı ($reason): ok=$ok err=$err") }
    }

    private fun rotateGimbal(targetPitch: Double, done: Done) {
        // Mutlak modda yaw/roll da hedeflenir; yalnızca pitch'i değiştirmek için göreli açı kullanılıyor.
        val current = gimbal?.value?.pitch ?: 0.0
        val rotation = GimbalAngleRotation().apply {
            mode = GimbalAngleRotationMode.RELATIVE_ANGLE
            pitch = targetPitch.coerceIn(-90.0, 20.0) - current
            roll = 0.0
            yaw = 0.0
            duration = 1.0
        }
        GimbalKey.KeyRotateByAngle.create().action(rotation, { _: EmptyMsg -> done(true, null) }, { e: IDJIError -> done(false, e.toString()) })
    }

    private fun takePhoto(done: Done) {
        KeyManager.getInstance().setValue(CameraKey.KeyCameraMode.create(), CameraMode.PHOTO_NORMAL, object : CommonCallbacks.CompletionCallback {
            override fun onSuccess() {
                CameraKey.KeyStartShootPhoto.create().action({ _: EmptyMsg -> done(true, null) }, { e: IDJIError -> done(false, e.toString()) })
            }

            override fun onFailure(error: IDJIError) = done(false, error.toString())
        })
    }

    // ---- Virtual Stick gönderim döngüsü + watchdog -------------------------------------
    /** Kumandanın çubukları −1…1: sol yatay, sol dikey, sağ yatay, sağ dikey; henüz gelmemiş olan null. */
    private fun sticks(): List<Double?> =
        listOf(stickLeftH, stickLeftV, stickRightH, stickRightV).map { it?.div(STICK_FULL) }

    private fun toParam(s: Stick) = VirtualStickFlightControlParam().apply {
        rollPitchCoordinateSystem = FlightCoordinateSystem.BODY
        rollPitchControlMode = RollPitchControlMode.VELOCITY
        yawControlMode = YawControlMode.ANGULAR_VELOCITY
        verticalControlMode = VerticalControlMode.VELOCITY
        roll = s.fwd * SIGN_FWD
        pitch = s.right * SIGN_RIGHT
        yaw = s.yawRate
        verticalThrottle = s.up
    }

    @Synchronized
    private fun startVsLoop() {
        vsTask?.cancel(false)
        watchdogHover = false
        vsTask = exec.scheduleAtFixedRate({ vsTick() }, 0, Protocol.STICK_PERIOD_MS, TimeUnit.MILLISECONDS)
    }

    @Synchronized
    private fun stopVsLoop() {
        vsTask?.cancel(false)
        vsTask = null
    }

    private fun vsTick() {
        try {
            if (Protocol.touched(sticks())) {  // pilot devralır: PC'yi ve Wi-Fi'ı beklemeden
                releaseControl("pilot kumandanın çubuğunu itti")
                event("pilot", JSONObject().put("state", "released"))
                return
            }
            var s = stick
            when (Protocol.watchdog(SystemClock.elapsedRealtime(), lastStickAt, clientConnected, clientGoneAt)) {
                Protocol.Watchdog.RELEASE -> {
                    releaseControl("yer istasyonu bağlantısı koptu")
                    event("watchdog", JSONObject().put("state", "released"))
                    return
                }
                Protocol.Watchdog.HOVER -> {
                    s = ZERO
                    if (!watchdogHover) {
                        watchdogHover = true
                        event("watchdog", JSONObject().put("state", "hover"))
                    }
                }
                Protocol.Watchdog.SEND -> {}
            }
            VirtualStickManager.getInstance().sendVirtualStickAdvancedParam(toParam(s))
        } catch (t: Throwable) {
            // scheduleAtFixedRate istisnada sessizce durur; döngü yaşamalı
            Log.e(TAG, "vsTick hatası", t)
        }
    }
}
