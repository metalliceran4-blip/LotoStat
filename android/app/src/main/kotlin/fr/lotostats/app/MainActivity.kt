package fr.lotostats.app

import android.app.Activity
import android.app.AlertDialog
import android.app.DatePickerDialog
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.util.Log
import android.view.Gravity
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.FileProvider
import java.io.File
import java.time.LocalDate

class MainActivity : Activity() {
    private lateinit var data: List<Draw>
    private lateinit var spJeu: Spinner
    private lateinit var btnDate: Button
    private lateinit var ballsRow: LinearLayout
    private lateinit var tvResult: TextView
    private var selDate: LocalDate = LocalDate.now()
    private var pendingApk: File? = null
    private val tag = "LotoStats"

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private fun log(msg: String) {
        Log.i(tag, msg)
        try {
            File(getExternalFilesDir(null) ?: filesDir, "lotostats.log").appendText("${java.util.Date()} $msg\n")
        } catch (e: Exception) { }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        data = Logic.parse(assets.open("donnees_loto.json").bufferedReader(Charsets.UTF_8).use { it.readText() })
        log("Demarrage version ${BuildConfig.VERSION_NAME} (depot=${BuildConfig.REPO}), ${data.size} tirages")
        buildUi()
        checkUpdate(false)
    }

    override fun onResume() {
        super.onResume()
        val f = pendingApk
        if (f != null && packageManager.canRequestPackageInstalls()) {
            pendingApk = null
            install(f)
        }
    }

    private fun button(text: String, color: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text
        setTextColor(Color.WHITE)
        setBackgroundColor(Color.parseColor(color))
        setOnClickListener { onClick() }
        layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(10) }
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor("#f2f3f8"))
        }
        root.addView(TextView(this).apply {
            text = "FDJ  LotoStats  v${BuildConfig.VERSION_NAME}"
            setTextColor(Color.WHITE)
            textSize = 20f
            setTypeface(null, Typeface.BOLD)
            setBackgroundColor(Color.parseColor("#262a85"))
            setPadding(dp(16), dp(18), dp(16), dp(18))
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        val body = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(16), dp(16), dp(24))
        }
        body.addView(TextView(this).apply {
            text = "Tirage statistique"
            textSize = 22f
            setTextColor(Color.parseColor("#1b1d4a"))
            setTypeface(null, Typeface.BOLD)
        })
        body.addView(TextView(this).apply {
            text = "Logique consensus : frequence + recence + retard, profil typique. Se recalcule a chaque nouveau tirage."
            setTextColor(Color.parseColor("#6b6f99"))
        })

        spJeu = Spinner(this)
        spJeu.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, Logic.JEUX)
        body.addView(spJeu, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(12) })

        btnDate = button("Date : $selDate", "#262a85") {
            DatePickerDialog(this, { _, y, m, d ->
                selDate = LocalDate.of(y, m + 1, d)
                btnDate.text = "Date : $selDate"
            }, selDate.year, selDate.monthValue - 1, selDate.dayOfMonth).show()
        }
        body.addView(btnDate)
        body.addView(button("Lancer le tirage", "#00953b") { launch() })

        ballsRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            setPadding(0, dp(16), 0, dp(8))
        }
        body.addView(ballsRow)
        tvResult = TextView(this).apply {
            typeface = Typeface.MONOSPACE
            textSize = 12f
            setTextColor(Color.parseColor("#1b1d4a"))
        }
        body.addView(tvResult)

        body.addView(button("Rechercher une mise a jour", "#667085") { checkUpdate(true) })
        body.addView(TextView(this).apply {
            text = "${data.size} tirages integres. Jouer comporte des risques : endettement, isolement, dependance. Appel 09 74 75 13 13 (non surtaxe)."
            textSize = 11f
            setTextColor(Color.parseColor("#6b6f99"))
            setPadding(0, dp(16), 0, 0)
        })

        val sv = ScrollView(this)
        sv.addView(body)
        root.addView(sv, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        setContentView(root)
    }

    private fun ball(text: String, color: String): TextView = TextView(this).apply {
        this.text = text
        gravity = Gravity.CENTER
        setTextColor(Color.WHITE)
        setTypeface(null, Typeface.BOLD)
        background = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.parseColor(color))
        }
        layoutParams = LinearLayout.LayoutParams(dp(44), dp(44)).apply { setMargins(dp(3), 0, dp(3), 0) }
    }

    private fun launch() {
        val jeu = spJeu.selectedItem as String
        val date = selDate.toString()
        ballsRow.removeAllViews()
        val r = Logic.statResult(data, jeu, date)
        if (r == null) {
            tvResult.text = "Aucun tirage au format actuel avant le $date pour $jeu."
            return
        }
        for (n in r.best) ballsRow.addView(ball("%02d".format(n), "#00b9f1"))
        ballsRow.addView(ball("${r.bc}", "#e63946"))
        tvResult.text = Logic.resultText(jeu, date, r)
        log("Tirage $jeu $date -> ${r.best} + ${r.bc}")
    }

    // ----- mise a jour de l'application (GitHub Releases) -----
    private fun checkUpdate(manual: Boolean) {
        if (BuildConfig.REPO.isEmpty()) {
            if (manual) Toast.makeText(this, "Version de developpement : depot GitHub non configure.", Toast.LENGTH_LONG).show()
            return
        }
        Thread {
            try {
                val info = Updater.check(BuildConfig.REPO, BuildConfig.VERSION_NAME)
                runOnUiThread { onCheck(info, manual) }
            } catch (e: Exception) {
                log("Verification impossible : $e")
                runOnUiThread { if (manual) Toast.makeText(this, "Verification impossible : ${e.message}", Toast.LENGTH_LONG).show() }
            }
        }.start()
    }

    private fun onCheck(info: Updater.Info?, manual: Boolean) {
        if (info == null) {
            log("A jour (${BuildConfig.VERSION_NAME})")
            if (manual) Toast.makeText(this, "Vous utilisez la derniere version (${BuildConfig.VERSION_NAME}).", Toast.LENGTH_LONG).show()
            return
        }
        AlertDialog.Builder(this)
            .setTitle("Mise a jour disponible")
            .setMessage("Version ${info.tag} disponible (actuelle : ${BuildConfig.VERSION_NAME}).\n\n${info.notes}\n\nVoulez-vous la mettre a jour maintenant ?")
            .setPositiveButton("Mettre a jour") { _, _ -> startDownload(info) }
            .setNegativeButton("Plus tard", null)
            .show()
    }

    private fun startDownload(info: Updater.Info) {
        val dlg = AlertDialog.Builder(this).setTitle("Telechargement").setMessage("0 %").setCancelable(false).show()
        Thread {
            try {
                val f = Updater.download(info, File(cacheDir, "updates")) { p -> runOnUiThread { dlg.setMessage("$p %") } }
                runOnUiThread { dlg.dismiss(); install(f) }
            } catch (e: Exception) {
                log("Telechargement echoue : $e")
                runOnUiThread {
                    dlg.dismiss()
                    AlertDialog.Builder(this).setTitle("Mise a jour").setMessage("Echec : ${e.message}").setPositiveButton("OK", null).show()
                }
            }
        }.start()
    }

    private fun install(f: File) {
        if (!packageManager.canRequestPackageInstalls()) {
            pendingApk = f
            AlertDialog.Builder(this)
                .setTitle("Autorisation requise")
                .setMessage("Android demande d'autoriser LotoStats a installer des applications. Active l'option, puis reviens ici : l'installation reprendra toute seule.")
                .setPositiveButton("Ouvrir les reglages") { _, _ ->
                    startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
                }
                .setNegativeButton("Annuler") { _, _ -> pendingApk = null }
                .show()
            return
        }
        val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", f)
        val i = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        log("Installation de ${f.name}")
        startActivity(i)
    }
}
