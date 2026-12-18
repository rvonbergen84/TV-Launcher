package io.github.rvonbergen84.tvlauncher

import android.graphics.BitmapFactory
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@RunWith(AndroidJUnit4::class)
@Config(sdk = [34])
class PicturesTest {
    private val context = RuntimeEnvironment.getApplication()

    @Test
    fun bothSetsByDefault() {
        val photos = Photos.load(context)
        assertEquals(12, photos.size)
        assertEquals(6, photos.count { it.url.contains("/aurora-") })
        assertEquals(6, photos.count { it.url.contains("/day-") })
    }

    @Test
    fun oneSetOnly() {
        Prefs.setPhotoThemes(context, setOf(Photos.Theme.AURORAS))
        val photos = Photos.load(context)
        assertEquals(6, photos.size)
        assertTrue(photos.all { it.url.contains("/aurora-") })
    }

    @Test
    fun oldSavedChoicesFallBackToBoth() {
        context.getSharedPreferences("tvlauncher", 0).edit().putStringSet("photo_themes", setOf("WILDLIFE")).commit()
        assertEquals(12, Photos.load(context).size)
    }

    @Test
    fun everyPictureDecodesAtTvSize() {
        Photos.load(context).forEach { photo ->
            val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            context.assets.open(photo.url.removePrefix(Photos.ASSET_PREFIX)).use { BitmapFactory.decodeStream(it, null, opts) }
            assertEquals(photo.url, 1920, opts.outWidth)
            assertEquals(photo.url, 1080, opts.outHeight)
            assertNotNull(photo.title)
        }
    }
}
