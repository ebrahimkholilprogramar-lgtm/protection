package com.parentalcontrol.child

import android.content.Intent
import android.net.VpnService
import android.os.ParcelFileDescriptor
import java.io.FileInputStream
import java.io.FileOutputStream
import java.nio.ByteBuffer
import kotlin.concurrent.thread

/**
 * A local, on-device VPN (no external server — all traffic stays on the phone)
 * used only to inspect outgoing DNS queries. Any domain not on the parent's
 * allow-list is answered with NXDOMAIN, so by default ALL sites are blocked
 * except the ones the parent has explicitly allowed.
 *
 * NOTE: this is a minimal reference implementation of the filtering logic
 * (DNS-level). Production hardening (handling DoH/DoT bypass, IPv6, UDP
 * fragmentation, TCP fallback for DNS) would need more work; this gives you
 * a working skeleton to build from in Android Studio.
 */
class LocalFilterVpnService : VpnService() {

    private var vpnInterface: ParcelFileDescriptor? = null
    private var running = false
    private lateinit var configStore: ConfigStore

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        configStore = ConfigStore(applicationContext)
        if (!configStore.browsingFilterEnabled) {
            stopSelf()
            return START_NOT_STICKY
        }
        startVpn()
        return START_STICKY
    }

    private fun startVpn() {
        val builder = Builder()
            .setSession("HomeSafetyFilter")
            .addAddress("10.111.222.1", 32)
            .addDnsServer("10.111.222.2")
            .addRoute("10.111.222.2", 32) // route only DNS traffic through our fake resolver
            .setMtu(1500)

        vpnInterface = builder.establish() ?: return
        running = true

        thread(start = true, name = "dns-filter-thread") {
            runFilterLoop()
        }
    }

    private fun runFilterLoop() {
        val input = FileInputStream(vpnInterface!!.fileDescriptor)
        val output = FileOutputStream(vpnInterface!!.fileDescriptor)
        val buffer = ByteArray(32767)

        while (running) {
            val length = try { input.read(buffer) } catch (e: Exception) { -1 }
            if (length <= 0) continue

            val packet = ByteBuffer.wrap(buffer, 0, length)
            val queriedDomain = DnsPacketParser.extractQueriedDomain(packet) ?: continue

            val allowed = isDomainAllowed(queriedDomain)
            if (allowed) {
                val response = DnsPacketParser.forwardToRealResolver(buffer.copyOf(length), length, protectSocket = { s -> protect(s) })
                if (response.isNotEmpty()) output.write(response)
            } else {
                val nxdomainResponse = DnsPacketParser.buildNxDomainResponse(buffer.copyOf(length), length)
                if (nxdomainResponse.isNotEmpty()) output.write(nxdomainResponse)
            }
        }
    }

    private fun isDomainAllowed(domain: String): Boolean {
        val allowList = configStore.getAllowedDomains()
        val normalized = domain.lowercase().removeSuffix(".")
        return allowList.any { allowedDomain ->
            normalized == allowedDomain || normalized.endsWith(".$allowedDomain")
        }
    }

    override fun onDestroy() {
        running = false
        vpnInterface?.close()
        super.onDestroy()
    }
}
