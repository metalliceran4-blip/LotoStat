package fr.lotostats.app

import org.json.JSONArray
import java.time.LocalDate
import java.util.Locale
import kotlin.math.abs
import kotlin.math.pow

data class Draw(val jeu: String, val date: String, val numbers: List<Int>, val extra: Int, val format: String)
data class Result(val best: List<Int>, val bc: Int, val n: Int, val fNums: Double, val fCh: Double,
                  val somme: Int, val impairs: Int, val bas: Int, val conf: Double, val lo: Int, val hi: Int)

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

    private fun z(v: List<Double>): List<Double> {
        val m = v.sum() / v.size
        var s = 0.0
        for (x in v) s += (x - m) * (x - m)
        val sd = Math.sqrt(s / v.size)
        return v.map { if (sd > 1e-12) (it - m) / sd else 0.0 }
    }

    private fun profilOk(c: List<Int>, lo: Int, hi: Int): Boolean {
        val odd = c.count { it % 2 == 1 }
        val low = c.count { it <= 24 }
        val sum = c.sum()
        return (odd == 2 || odd == 3) && (low == 2 || low == 3) && sum in lo..hi
    }

    /** Meme logique consensus que la version Windows (frequence totale + recente + retard, profil typique). */
    fun statResult(data: List<Draw>, jeu: String, dateIso: String): Result? {
        val d = data.filter { inSelection(jeu, it.jeu) && it.format == "nouveau" && it.date < dateIso }.sortedBy { it.date }
        if (d.isEmpty()) return null
        val n = d.size
        val cnt = IntArray(64); val wf = DoubleArray(64); val last = IntArray(64) { -1 }
        val cch = IntArray(64); val wch = DoubleArray(64); val lch = IntArray(64) { -1 }
        val sums = ArrayList<Int>(n)
        for ((i, t) in d.withIndex()) {
            val w = 0.995.pow((n - 1 - i).toDouble())
            for (x in t.numbers) { cnt[x]++; wf[x] += w; last[x] = i }
            cch[t.extra]++; wch[t.extra] += w; lch[t.extra] = i
            sums.add(t.numbers.sum())
        }
        val zf = z((1..49).map { cnt[it].toDouble() })
        val zw = z((1..49).map { wf[it] })
        val zr = z((1..49).map { (n - 1 - last[it]).toDouble() })
        val score = DoubleArray(50) { if (it == 0) 0.0 else (zf[it - 1] + zw[it - 1] + zr[it - 1]) / 3 }
        val ss = sums.sorted()
        val lo = ss[(0.10 * (ss.size - 1)).toInt()]
        val hi = ss[(0.90 * (ss.size - 1)).toInt()]
        val cands = (1..49).sortedWith(compareByDescending<Int> { score[it] }.thenBy { it }).take(15)
        var best: List<Int>? = null
        var bs = 0.0
        for (a in 0 until 11) for (b in a + 1 until 12) for (c in b + 1 until 13) for (e in c + 1 until 14) for (f in e + 1 until 15) {
            val comb = listOf(cands[a], cands[b], cands[c], cands[e], cands[f])
            if (!profilOk(comb, lo, hi)) continue
            var ts = 0.0
            for (x in comb) ts += score[x]
            if (best == null || ts > bs) { best = comb; bs = ts }
        }
        val bestSorted = (best ?: cands.take(5)).sorted()
        val cz0 = z((1..10).map { cch[it].toDouble() })
        val cz1 = z((1..10).map { wch[it] })
        val cz2 = z((1..10).map { (n - 1 - lch[it]).toDouble() })
        val cs = DoubleArray(11) { if (it == 0) 0.0 else (cz0[it - 1] + cz1[it - 1] + cz2[it - 1]) / 3 }
        val bc = (1..10).sortedWith(compareByDescending<Int> { cs[it] }.thenBy { it }).first()
        val conf = d.count { profilOk(it.numbers, lo, hi) }.toDouble() / n
        val fNums = (bestSorted.sumOf { cnt[it] }.toDouble() / 5.0 / n) / (5.0 / 49.0)
        val fCh = (cch[bc].toDouble() / n) / (1.0 / 10.0)
        return Result(bestSorted, bc, n, fNums, fCh, bestSorted.sum(), bestSorted.count { it % 2 == 1 }, bestSorted.count { it <= 24 }, conf, lo, hi)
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
            "Profil : somme ${r.somme} (plage typique ${r.lo}-${r.hi}), ${r.impairs} impairs, ${r.bas} numeros <= 24",
            "   (ce profil est celui de ${Math.round(r.conf * 100)}% des tirages historiques)",
            "Facteur de frequence des 5 numeros : x${f2(r.fNums)}",
            "   (ils sortent en moyenne $pct% $plusMoins souvent que la moyenne)",
            "Facteur de frequence du numero Chance : x${f2(r.fCh)}",
            "Facteur de chance REEL de gagner : x1.00",
            "   (toute grille a la meme probabilite : 1 sur ${sp(COMBI)} = ${String.format(Locale.US, "%.7f", p)} %)",
            "",
            "Logique : consensus de 3 indicateurs (frequence totale, frequence recente,",
            "retard) + profil typique. Ce n'est pas une prediction :",
            "chaque tirage est independant."
        ).filterNotNull().joinToString("\n")
    }
}
