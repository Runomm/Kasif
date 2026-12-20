package com.droneharitalama.bridge

import com.droneharitalama.bridge.Protocol.Watchdog
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.IOException

class ProtocolTest {
    companion object {
        // 2.0/tests/unit/test_protocol.py bu değeri buradan okur: iki taraf aynı kanıtı hesaplamalı
        const val PROOF_VECTOR = "99aa27a47f7f26e4834e400ddfaa9d804240faf7e61f451680e4c9159176e601"
        // Sözleşme 3: oturum anahtarı, imzalı satır ve video imzası; test_protocol.py bunları da buradan okur
        const val SESSION_VECTOR = "8e7c754c0f16d4e2d9e107cc113a5a5360941de5146119a85e13cafebb6f9e41"
        const val SEALED_VECTOR = "1 f718495e44b45d33a32bff64aeac3be3 {\"type\":\"pong\",\"seq\":1}"
        const val VIDEO_TAG_VECTOR = "2ca0a0c64dd9c853514ba01cf6197ba5"
        val KEY = ByteArray(32) { it.toByte() }
        val BRIDGE_NONCE = "00".repeat(16)
        val PC_NONCE = "ff".repeat(16)

        fun ip(vararg parts: Int) = ByteArray(4) { parts[it].toByte() }
    }

    @Test
    fun watchdogSendsHoversAndReleases() {
        // stick taze, yer istasyonu bağlı -> komut gönderilir
        assertEquals(Watchdog.SEND, Protocol.watchdog(now = 10_000, lastStickAt = 9_900, clientConnected = true, clientGoneAt = 0))
        // 500 ms'den uzun süredir stick yok -> hover
        assertEquals(Watchdog.HOVER, Protocol.watchdog(now = 10_000, lastStickAt = 9_400, clientConnected = true, clientGoneAt = 0))
        // yer istasyonu az önce koptu -> henüz bırakma, hover
        assertEquals(Watchdog.HOVER, Protocol.watchdog(now = 10_000, lastStickAt = 9_000, clientConnected = false, clientGoneAt = 9_500))
        // kısa kopma (5 s) -> hâlâ hover: ağ dönünce keşif sürer
        assertEquals(Watchdog.HOVER, Protocol.watchdog(now = 20_000, lastStickAt = 14_000, clientConnected = false, clientGoneAt = 15_000))
        // yer istasyonu 10 s'den uzun süredir yok -> kontrol pilota
        assertEquals(Watchdog.RELEASE, Protocol.watchdog(now = 20_000, lastStickAt = 8_000, clientConnected = false, clientGoneAt = 9_900))
    }

    @Test
    fun pilotStickTakesOver() {
        assertFalse(Protocol.touched(listOf(null, null, null, null)))   // DJI daha hiç bildirmedi
        assertFalse(Protocol.touched(listOf(0.0, 0.05, -0.15, null)))   // ölü bölge ve eşik: dokunulmadı
        assertTrue(Protocol.touched(listOf(null, null, null, 0.2)))     // tek bildirilen çubuk da yeter
        assertTrue(Protocol.touched(listOf(0.0, 0.0, -1.0, 0.0)))
    }

    @Test
    fun unsafeChoicesAreRefused() {
        assertFalse("NEVER" in Protocol.URGENT_STOP_MODES)   // kumandadan durdurma kapatılamaz
        assertEquals(listOf("HOVER", "LANDING", "GOHOME"), Protocol.FAILSAFE_ACTIONS)
    }

    @Test
    fun videoHeaderCarriesTheSequenceNumber() {
        val header = Protocol.videoHeader(Protocol.CODEC_H264, true, 0xFFFF, 1280, 720, 1L, 2L, 3)
        assertEquals(Protocol.VIDEO_HEADER_SIZE, header.size)
        assertEquals(0x01, header[5].toInt())                                                  // I-kare bayrağı
        assertEquals(0xFFFF, ((header[6].toInt() and 0xFF) shl 8) or (header[7].toInt() and 0xFF)) // sıra numarası
        assertEquals(1280, ((header[8].toInt() and 0xFF) shl 8) or (header[9].toInt() and 0xFF))
    }

    @Test
    fun sessionKeyAndSignaturesMatchThePcSide() {
        val session = Protocol.sessionKey(KEY, BRIDGE_NONCE, PC_NONCE)
        assertEquals(SESSION_VECTOR, Protocol.hex(session))
        assertEquals(SEALED_VECTOR, Protocol.seal(session, Protocol.BRIDGE_LABEL, 1, "{\"type\":\"pong\",\"seq\":1}"))
        val header = ByteArray(32) { it.toByte() }
        assertEquals(VIDEO_TAG_VECTOR, Protocol.hex(Protocol.videoTag(session, header, "kasif".toByteArray())))
    }

    @Test
    fun openChecksSignatureSequenceAndDirection() {
        val session = Protocol.sessionKey(KEY, BRIDGE_NONCE, PC_NONCE)
        val ping = "{\"type\":\"ping\",\"seq\":1}"
        val line = Protocol.seal(session, Protocol.PC_LABEL, 1, ping)
        assertEquals(ping, Protocol.open(session, Protocol.PC_LABEL, 1, line))
        assertNull(Protocol.open(session, Protocol.PC_LABEL, 2, line))                     // tekrar ya da araya giren satır
        assertNull(Protocol.open(session, Protocol.BRIDGE_LABEL, 1, line))                 // yönü ters: geri yollanmış
        assertNull(Protocol.open(session, Protocol.PC_LABEL, 1, line.replace("ping", "pong"))) // yolda değiştirilmiş
        assertNull(Protocol.open(session, Protocol.PC_LABEL, 1, ping))                     // imzasız
        assertNull(Protocol.open(ByteArray(32), Protocol.PC_LABEL, 1, line))              // başka oturumun anahtarı
        assertNull(Protocol.open(session, Protocol.PC_LABEL, 1, "+$line"))                // sıra yalnız rakam
        assertNotEquals(                                                                    // her oturumda başka anahtar
            Protocol.hex(Protocol.sessionKey(KEY, BRIDGE_NONCE, PC_NONCE)),
            Protocol.hex(Protocol.sessionKey(KEY, PC_NONCE, BRIDGE_NONCE))
        )
    }

    @Test
    fun proofMatchesThePcSide() {
        assertEquals(PROOF_VECTOR, Protocol.proof(KEY, "gs", BRIDGE_NONCE, PC_NONCE))
    }

    @Test
    fun oneSidesProofIsUselessForTheOther() {
        // Köprünün kanıtı PC'nin kanıtı yerine geçemez: etiket ve soruların sırası farklı
        assertNotEquals(Protocol.proof(KEY, "gs", BRIDGE_NONCE, PC_NONCE), Protocol.proof(KEY, "bridge", PC_NONCE, BRIDGE_NONCE))
    }

    @Test
    fun pcMustProveItKnowsTheKey() {
        val mac = Protocol.proof(KEY, "gs", BRIDGE_NONCE, PC_NONCE)
        assertTrue(Protocol.pcProven(KEY, BRIDGE_NONCE, "auth", Protocol.VERSION, PC_NONCE, mac))
        assertFalse(Protocol.pcProven(KEY, BRIDGE_NONCE, "auth", Protocol.VERSION, PC_NONCE, "0".repeat(64)))  // yanlış kanıt
        assertFalse(Protocol.pcProven(KEY, "11".repeat(16), "auth", Protocol.VERSION, PC_NONCE, mac))  // başka bağlantının kanıtı
        assertFalse(Protocol.pcProven(ByteArray(32), BRIDGE_NONCE, "auth", Protocol.VERSION, PC_NONCE, mac))  // başka anahtar
        assertFalse(Protocol.pcProven(KEY, BRIDGE_NONCE, "hello", Protocol.VERSION, PC_NONCE, mac))
        assertFalse(Protocol.pcProven(KEY, BRIDGE_NONCE, "auth", 1, PC_NONCE, mac))
        assertFalse(Protocol.pcProven(KEY, BRIDGE_NONCE, "auth", Protocol.VERSION, "kısa", mac))
    }

    @Test
    fun nonceIsFreshHex() {
        val a = Protocol.nonce()
        assertTrue(Protocol.isNonce(a))
        assertNotEquals(a, Protocol.nonce())
        assertFalse(Protocol.isNonce("FF".repeat(16)))  // büyük harf değil
        assertFalse(Protocol.isNonce("0".repeat(31)))
    }

    @Test
    fun keyIsSixtyFourLowercaseHexDigits() {
        assertArrayEquals(KEY, Protocol.parseKey(Protocol.hex(KEY)))
        assertNull(Protocol.parseKey(""))                       // local.properties'te anahtar yok
        assertNull(Protocol.parseKey("0".repeat(63)))
        assertNull(Protocol.parseKey("g".repeat(64)))
        assertNull(Protocol.parseKey(Protocol.hex(KEY).uppercase()))
    }

    @Test
    fun onlyTheLocalNetworkIsServed() {
        // hotspot (/24): telefon 192.168.43.1, PC 192.168.43.20
        assertTrue(Protocol.fromLocalNetwork(ip(192, 168, 43, 1), ip(192, 168, 43, 20), 24))
        assertFalse(Protocol.fromLocalNetwork(ip(192, 168, 43, 1), ip(192, 168, 44, 20), 24))
        // küçük hotspot ağı (/28)
        assertTrue(Protocol.fromLocalNetwork(ip(172, 20, 10, 1), ip(172, 20, 10, 2), 28))
        // mobil veri: maske /32, karşı taraf aynı ağda olamaz
        assertFalse(Protocol.fromLocalNetwork(ip(10, 45, 3, 7), ip(10, 45, 3, 8), 32))
        // taşıyıcının paylaşılan adresleri (100.64/10) özel ağ sayılmaz
        assertFalse(Protocol.fromLocalNetwork(ip(100, 64, 1, 2), ip(100, 64, 3, 4), 10))
        assertFalse(Protocol.fromLocalNetwork(ip(192, 168, 43, 1), ip(192, 168, 43, 20), 0))
        assertFalse(Protocol.fromLocalNetwork(ByteArray(16), ByteArray(16), 64))  // IPv6
    }

    @Test
    fun usbIsServed() {
        // adb forward: PC'nin bağlantısı telefonun içinden gelir, iki uç da 127/8 (maske ne olursa olsun)
        assertTrue(Protocol.fromLocalNetwork(ip(127, 0, 0, 1), ip(127, 0, 0, 1), 8))
        assertTrue(Protocol.fromLocalNetwork(ip(127, 0, 0, 1), ip(127, 0, 0, 1), 32))
        // yalnız bir ucu 127/8 olan bağlantı yerel sayılmaz
        assertFalse(Protocol.fromLocalNetwork(ip(127, 0, 0, 1), ip(192, 168, 43, 20), 8))
        assertFalse(Protocol.fromLocalNetwork(ip(192, 168, 43, 1), ip(127, 0, 0, 1), 24))
    }

    @Test
    fun batteryIsWrittenForThePilot() {
        assertEquals("Drone pili %53  ~13 dk", Protocol.batteryText(53, 801))
        assertEquals("Drone pili %98", Protocol.batteryText(98, 0))      // yerdeyken DJI süre vermiyor
        assertEquals("Drone pili —", Protocol.batteryText(null, 801))    // drone bağlı değil: eski süre de yazılmaz
    }

    @Test
    fun linesAreReadWithALimit() {
        val input = ByteArrayInputStream("{\"a\":1}\n\nşey".toByteArray(Charsets.UTF_8))
        assertEquals("{\"a\":1}", Protocol.readLine(input))
        assertEquals("", Protocol.readLine(input))
        assertEquals("şey", Protocol.readLine(input))   // akış bitti, son satır yarım
        assertNull(Protocol.readLine(input))
        val long = ByteArrayInputStream(ByteArray(100) { 'x'.code.toByte() })
        assertThrows(IOException::class.java) { Protocol.readLine(long, maxBytes = 64) }
    }
}
