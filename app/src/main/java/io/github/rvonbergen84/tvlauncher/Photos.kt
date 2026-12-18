package io.github.rvonbergen84.tvlauncher

import android.content.Context

/**
 * Background pictures: dreamy auroras and daytime scenes made for this launcher
 * (generator: `tools/scenery.py`), bundled in `assets/backgrounds/`. Nothing is
 * downloaded, so they show instantly and work offline.
 */
object Photos {
    /** The two sets the user can switch on and off. */
    enum class Theme(val label: String, val prefix: String) {
        AURORAS("Auroras", "aurora-"),
        DAYTIME("Daytime", "day-"),
    }

    /** [url] is "asset:backgrounds/<file>". */
    data class Photo(val url: String, val title: String)

    const val ASSET_PREFIX = "asset:"
    private const val FOLDER = "backgrounds"

    /** Every bundled picture in the chosen sets, shuffled. */
    fun load(context: Context): List<Photo> {
        val themes = Prefs.photoThemes(context)
        val files = context.assets.list(FOLDER).orEmpty().filter { it.endsWith(".jpg") }.sorted()
        return files
            .filter { file -> themes.any { file.startsWith(it.prefix) } }
            .map { Photo("$ASSET_PREFIX$FOLDER/$it", titleFor(it)) }
            .shuffled()
    }

    /** "day-03-river-sunset.jpg" -> "River, sunset". */
    private fun titleFor(file: String): String {
        val words = file.removeSuffix(".jpg").split('-').drop(2)
        if (words.isEmpty()) return "Aurora"
        return words.joinToString(", ").replaceFirstChar { it.uppercase() }
    }
}
