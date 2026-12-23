package fr.lotostats.app

import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

object Updater {
    data class Info(val tag: String, val notes: String, val url: String, val name: String, val shaUrl: String?)

    fun parseVersion(s: String): List<Int>? {
        val m = Regex("^\\s*v?(\\d+)\\.(\\d+)\\.(\\d+)").find(s) ?: return null
        return m.groupValues.drop(1).map { it.toInt() }
    }

    fun isNewer(latest: String, current: String): Boolean {
        val a = parseVersion(latest) ?: return false
        val b = parseVersion(current) ?: return false
        for (i in 0..2) if (a[i] != b[i]) return a[i] > b[i]
        return false
    }

    private fun httpGet(url: String): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 20000
        c.readTimeout = 30000
        c.instanceFollowRedirects = true
        c.setRequestProperty("User-Agent", "LotoStats-Android")
        c.setRequestProperty("Accept", "application/vnd.github+json")
        return c.inputStream.use { it.readBytes() }
    }

    /** null si a jour ; exception si une version plus recente existe mais sans APK. */
    fun check(repo: String, current: String): Info? {
        val rel = JSONObject(String(httpGet("https://api.github.com/repos/$repo/releases/latest"), Charsets.UTF_8))
        val tag = rel.optString("tag_name", "")
        if (!isNewer(tag, current)) return null
        val assets = rel.optJSONArray("assets")
        var apk: JSONObject? = null
        var sha: JSONObject? = null
        if (assets != null) {
            val re = Regex("^LotoStats-\\d+\\.\\d+\\.\\d+\\.apk$")
            for (i in 0 until assets.length()) {
                val a = assets.getJSONObject(i)
                if (re.matches(a.optString("name"))) apk = a
            }
            if (apk != null) for (i in 0 until assets.length()) {
                val a = assets.getJSONObject(i)
                if (a.optString("name") == apk.optString("name") + ".sha256") sha = a
            }
        }
        if (apk == null) throw RuntimeException("Version $tag publiee sans APK.")
        return Info(tag, rel.optString("body", "").take(600), apk.getString("browser_download_url"), apk.getString("name"),
            sha?.getString("browser_download_url"))
    }

    fun download(info: Info, dir: File, progress: (Int) -> Unit): File {
        if (!info.url.startsWith("https://github.com/")) throw RuntimeException("URL de telechargement inattendue.")
        dir.mkdirs()
        val dest = File(dir, info.name)
        val c = URL(info.url).openConnection() as HttpURLConnection
        c.connectTimeout = 20000
        c.readTimeout = 60000
        c.instanceFollowRedirects = true
        c.setRequestProperty("User-Agent", "LotoStats-Android")
        val total = c.contentLengthLong
        val md = MessageDigest.getInstance("SHA-256")
        var done = 0L
        c.inputStream.use { input ->
            dest.outputStream().use { out ->
                val buf = ByteArray(65536)
                while (true) {
                    val n = input.read(buf)
                    if (n < 0) break
                    out.write(buf, 0, n)
                    md.update(buf, 0, n)
                    done += n
                    if (total > 0) progress((done * 100 / total).toInt())
                }
            }
        }
        if (info.shaUrl != null) {
            val expected = String(httpGet(info.shaUrl), Charsets.UTF_8).trim().split(Regex("\\s+"))[0].lowercase()
            val actual = md.digest().joinToString("") { "%02x".format(it) }
            if (expected != actual) {
                dest.delete()
                throw RuntimeException("Somme de controle SHA-256 invalide : installation annulee.")
            }
        }
        return dest
    }
}
