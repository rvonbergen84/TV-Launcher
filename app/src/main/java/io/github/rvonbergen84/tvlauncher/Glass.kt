package io.github.rvonbergen84.tvlauncher

import androidx.compose.foundation.border
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt

/** The blurred copy of the current background, and the screen size it is drawn at. */
val LocalBackdrop = staticCompositionLocalOf<ImageBitmap?> { null }
val LocalScreenPx = staticCompositionLocalOf { IntSize.Zero }

/**
 * Frosted glass. Real backdrop blur isn't available on every Android TV version, so each
 * glass element draws the part of the already-blurred background that sits behind it,
 * then a tint, a light top sheen and a hairline edge.
 */
fun Modifier.glass(
    radius: Dp,
    tint: Color = Color.White.copy(alpha = 0.12f),
    edge: Color = Color.White.copy(alpha = 0.26f),
    sheen: Boolean = true,
): Modifier = composed {
    val backdrop = LocalBackdrop.current
    val screen = LocalScreenPx.current
    var pos by remember { mutableStateOf(Offset.Zero) }
    val shape = RoundedCornerShape(radius)
    this
        .onGloballyPositioned { pos = it.positionInRoot() }
        .clip(shape)
        .drawBehind {
            if (backdrop != null && screen != IntSize.Zero) {
                drawImage(
                    backdrop,
                    dstOffset = IntOffset(-pos.x.roundToInt(), -pos.y.roundToInt()),
                    dstSize = screen,
                )
            }
            drawRect(tint)
        }
        .drawWithContent {
            drawContent()
            if (sheen) {
                drawRect(Brush.verticalGradient(0f to Color.White.copy(alpha = 0.22f), 0.42f to Color.Transparent))
            }
        }
        .border(0.75.dp, edge, shape)
}

/** A soft warm glow around a rounded shape, drawn outside it. [amount] fades it in and out. */
fun Modifier.glow(amount: () -> Float, radius: Dp): Modifier = drawBehind {
    val a = amount()
    if (a <= 0f) return@drawBehind
    val r = radius.toPx()
    drawIntoCanvas { canvas ->
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG)
        // Two true blurs that spread only outward: warm white close in, soft pink further out.
        for ((colour, blur) in listOf(Color(0xFFFFEEE4).copy(alpha = 0.9f * a) to 14.dp, Color(0xFFFFC4DE).copy(alpha = 0.6f * a) to 34.dp)) {
            paint.color = colour.toArgb()
            paint.maskFilter = android.graphics.BlurMaskFilter(blur.toPx(), android.graphics.BlurMaskFilter.Blur.OUTER)
            canvas.nativeCanvas.drawRoundRect(0f, 0f, size.width, size.height, r, r, paint)
        }
    }
}
