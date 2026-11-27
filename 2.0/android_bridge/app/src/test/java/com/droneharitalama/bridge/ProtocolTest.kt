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
        // yer istasyonu 1 s'den uzun süredir yok -> kontrol pilota
        assertEquals(Watchdog.RELEASE, Protocol.watchdog(now = 10_000, lastStickAt = 8_000, clientConnected = false, clientGoneAt = 8_900))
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
