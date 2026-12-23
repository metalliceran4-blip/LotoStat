package fr.lotostats.app

import org.json.JSONArray
import java.time.LocalDate
import java.util.Locale
import kotlin.math.abs
import kotlin.math.pow

data class Draw(val jeu: String, val date: String, val numbers: List<Int>, val extra: Int, val format: String)
data class Result(val best: List<Int>, val bc: Int, val n: Int, val fNums: Double, val fCh: Double)

object Logic {
    const val GROUPE_GRANDS = "Grands Lotos"
    val JEUX = listOf("Loto", GROUPE_GRANDS)
    private val GRANDS = setOf("Super Loto", "Grand Loto", "Grand Loto de Noel")
    fun groupe(jeu: String): String = if (jeu in GRANDS) GROUPE_GRANDS else jeu
    fun inSelection(sel: String, jeu: String): Boolean = sel == jeu || groupe(jeu) == sel
    private val JOURS = listOf("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
    private val MOIS = listOf("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre", "decembre")
    const val COMBI = 19068840L

    fun parse(json: String): List<Draw> {
        val arr = JSONArray(json)
        val out = ArrayList<Draw>(arr.length())
        for (i in 0 until arr.length()) {
            val o = arr.getJSONObject(i)
            val nums = o.getJSONArray("numbers")
            out.add(Draw(o.getString("jeu"), o.getString("date"), List(nums.length()) { nums.getInt(it) }, o.getInt("extra"), o.getString("format")))
        }
        return out
    }

    fun sp(n: Long): String = n.toString().reversed().chunked(3).joinToString(" ").reversed()
    private fun f2(x: Double): String = String.format(Locale.US, "%.2f", x)

    fun frDate(s: String): String = try {
        val d = LocalDate.parse(s)
        "${JOURS[d.dayOfWeek.value - 1]} ${d.dayOfMonth} ${MOIS[d.monthValue - 1]} ${d.year}"
    } catch (e: Exception) { s }

    /** Meme algorithme que la version Windows : historique du jeu strictement avant la date. */
    fun statResult(data: List<Draw>, jeu: String, dateIso: String): Result? {
        val d = data.filter { inSelection(jeu, it.jeu) && it.format == "nouveau" && it.date < dateIso }.sortedBy { it.date }
        if (d.isEmpty()) return null
        val n = d.size
        val freq = DoubleArray(64)
        val ch = DoubleArray(64)
        var ws = 0.0
        for ((i, t) in d.withIndex()) {
            val w = 0.995.pow((n - 1 - i).toDouble())
            ws += w
            for (x in t.numbers) freq[x] += w
            ch[t.extra] += w
        }
        val sc = DoubleArray(50) { if (it == 0) 0.0 else freq[it] / ws }
        val best = (1..49).sortedWith(compareByDescending<Int> { sc[it] }.thenBy { it }).take(5).sorted()
        val bc = (1..10).sortedWith(compareByDescending<Int> { ch[it] }.thenBy { it }).first()
        val fNums = (best.sumOf { sc[it] } / 5.0) / (5.0 / 49.0)
        val tot = ch.sum().let { if (it == 0.0) 1.0 else it }
        val fCh = (ch[bc] / tot) / (1.0 / 10.0)
        return Result(best, bc, n, fNums, fCh)
    }

    fun resultText(jeu: String, date: String, r: Result): String {
        val p = 100.0 / COMBI
        val plusMoins = if (r.fNums >= 1) "plus" else "moins"
        val pct = Math.round(abs(r.fNums - 1) * 100)
        return listOf(
            "$jeu - ${frDate(date)}",
            if (jeu == GROUPE_GRANDS) "Regroupement : Super Loto + Grand Loto + Grand Loto de Noel" else null,
            "Base : ${r.n} tirages anterieurs (tout l'historique)",
            "",
            "Grille : " + r.best.joinToString(" - ") { "%02d".format(it) } + "  +  Chance ${r.bc}",
            "",
            "Facteur de frequence des 5 numeros : x${f2(r.fNums)}",
            "   (ils sortent en moyenne $pct% $plusMoins souvent que la moyenne)",
            "Facteur de frequence du numero Chance : x${f2(r.fCh)}",
            "Facteur de chance REEL de gagner : x1.00",
            "   (toute grille a la meme probabilite : 1 sur ${sp(COMBI)} = ${String.format(Locale.US, "%.7f", p)} %)",
            "",
            "Cette grille est la plus frequente dans l'historique,",
            "pas une prediction : chaque tirage est independant."
        ).filterNotNull().joinToString("\n")
    }
}
