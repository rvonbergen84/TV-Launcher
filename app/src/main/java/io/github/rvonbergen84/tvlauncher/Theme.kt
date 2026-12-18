package io.github.rvonbergen84.tvlauncher

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.tv.material3.Typography

/** Geist for everything, Geist Mono for small labels only. Fonts: OFL, see assets/licenses. */
val Geist = FontFamily(
    Font(R.font.geist_ultralight, FontWeight.ExtraLight),
    Font(R.font.geist_light, FontWeight.Light),
    Font(R.font.geist_regular, FontWeight.Normal),
)
val GeistMono = FontFamily(Font(R.font.geist_mono_regular, FontWeight.Normal))

/** Warm ivory: the accent for focus rings and the selected tile's name. */
val Ivory = Color(0xFFFFF8EE)

/** TV Material's type scale, all in Geist. */
fun geistTypography(): Typography {
    val t = Typography()
    fun TextStyle.g() = copy(fontFamily = Geist)
    return t.copy(
        displayLarge = t.displayLarge.g(), displayMedium = t.displayMedium.g(), displaySmall = t.displaySmall.g(),
        headlineLarge = t.headlineLarge.g(), headlineMedium = t.headlineMedium.g(), headlineSmall = t.headlineSmall.g(),
        titleLarge = t.titleLarge.g(), titleMedium = t.titleMedium.g(), titleSmall = t.titleSmall.g(),
        bodyLarge = t.bodyLarge.g(), bodyMedium = t.bodyMedium.g(), bodySmall = t.bodySmall.g(),
        labelLarge = t.labelLarge.g(), labelMedium = t.labelMedium.g(), labelSmall = t.labelSmall.g(),
    )
}

/** Thin-line weather icon for a WMO weather code (as Open-Meteo reports it). */
@Composable
fun WeatherIcon(code: Int, isDay: Boolean, modifier: Modifier, color: Color) {
    val label = describeWeather(code)
    Canvas(modifier.semantics { contentDescription = label }) {
        val s = size.minDimension
        val line = Stroke(width = s * 0.075f, cap = StrokeCap.Round)
        when (code) {
            0 -> if (isDay) sun(Offset(s / 2, s / 2), s * 0.2f, s * 0.12f, color, line) else moon(s, color, line)
            1, 2 -> {
                if (isDay) sun(Offset(s * 0.36f, s * 0.36f), s * 0.13f, s * 0.08f, color, line)
                cloud(s, color, line, shiftY = s * 0.08f)
            }
            3 -> cloud(s, color, line)
            45, 48 -> repeat(3) { i ->
                val y = s * (0.32f + i * 0.18f)
                drawLine(color, Offset(s * 0.15f, y), Offset(s * 0.85f, y), line.width, StrokeCap.Round)
            }
            in 71..77, 85, 86 -> {
                cloud(s, color, line, shiftY = -s * 0.1f)
                listOf(0.32f, 0.5f, 0.68f).forEach { x -> drawCircle(color, s * 0.045f, Offset(s * x, s * 0.84f)) }
            }
            in 95..99 -> {
                cloud(s, color, line, shiftY = -s * 0.1f)
                val bolt = Path().apply {
                    moveTo(s * 0.54f, s * 0.6f); lineTo(s * 0.44f, s * 0.78f); lineTo(s * 0.56f, s * 0.78f); lineTo(s * 0.46f, s * 0.96f)
                }
                drawPath(bolt, color, style = line)
            }
            in 51..67, in 80..82 -> {
                cloud(s, color, line, shiftY = -s * 0.1f)
                listOf(0.34f, 0.52f, 0.7f).forEach { x ->
                    drawLine(color, Offset(s * x, s * 0.74f), Offset(s * (x - 0.06f), s * 0.92f), line.width, StrokeCap.Round)
                }
            }
            else -> cloud(s, color, line)
        }
    }
}

private fun DrawScope.sun(c: Offset, r: Float, ray: Float, color: Color, line: Stroke) {
    drawCircle(color, r, c, style = line)
    for (i in 0 until 8) {
        val a = Math.toRadians(i * 45.0)
        val from = r + ray * 0.5f
        val to = r + ray * 1.4f
        drawLine(
            color,
            Offset(c.x + (from * Math.cos(a)).toFloat(), c.y + (from * Math.sin(a)).toFloat()),
            Offset(c.x + (to * Math.cos(a)).toFloat(), c.y + (to * Math.sin(a)).toFloat()),
            line.width, StrokeCap.Round,
        )
    }
}

private fun DrawScope.moon(s: Float, color: Color, line: Stroke) {
    val outer = Path().apply { addOval(Rect(Offset(s / 2, s / 2), s * 0.3f)) }
    val bite = Path().apply { addOval(Rect(Offset(s * 0.64f, s * 0.38f), s * 0.26f)) }
    drawPath(Path.combine(PathOperation.Difference, outer, bite), color, style = line)
}

private fun DrawScope.cloud(s: Float, color: Color, line: Stroke, shiftY: Float = 0f) {
    val y = s * 0.58f + shiftY
    val parts = listOf(
        Path().apply { addOval(Rect(Offset(s * 0.38f, y - s * 0.06f), s * 0.16f)) },
        Path().apply { addOval(Rect(Offset(s * 0.58f, y - s * 0.1f), s * 0.2f)) },
        Path().apply { addRoundRect(RoundRect(Rect(s * 0.16f, y - s * 0.04f, s * 0.86f, y + s * 0.14f), CornerRadius(s * 0.09f))) },
    )
    val shape = parts.reduce { a, b -> Path.combine(PathOperation.Union, a, b) }
    drawPath(shape, color, style = line)
}

private fun describeWeather(code: Int) = when (code) {
    0 -> "Clear"
    1, 2 -> "Partly cloudy"
    3 -> "Cloudy"
    45, 48 -> "Fog"
    in 51..67, in 80..82 -> "Rain"
    in 71..77, 85, 86 -> "Snow"
    in 95..99 -> "Thunderstorms"
    else -> "Weather"
}
