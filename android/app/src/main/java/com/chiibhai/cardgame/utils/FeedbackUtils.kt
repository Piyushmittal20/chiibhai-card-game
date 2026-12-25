package com.chiibhai.cardgame.utils

import android.content.Context
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager

object FeedbackUtils {
    fun playCardClick(context: Context, soundEnabled: Boolean, hapticsEnabled: Boolean) {
        if (hapticsEnabled) vibrate(context, 18L)
        if (soundEnabled) playTone(ToneGenerator.TONE_PROP_BEEP, 40)
    }

    fun playTrickWon(context: Context, soundEnabled: Boolean, hapticsEnabled: Boolean) {
        if (hapticsEnabled) vibrate(context, 45L)
        if (soundEnabled) playTone(ToneGenerator.TONE_PROP_ACK, 110)
    }

    fun playRoundWon(context: Context, soundEnabled: Boolean, hapticsEnabled: Boolean) {
        if (hapticsEnabled) vibrate(context, 80L)
        if (soundEnabled) playTone(ToneGenerator.TONE_SUP_CONFIRM, 220)
    }

    private fun vibrate(context: Context, millis: Long) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                val vm = context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
                vm.defaultVibrator.vibrate(
                    VibrationEffect.createOneShot(millis, VibrationEffect.DEFAULT_AMPLITUDE)
                )
            } else {
                @Suppress("DEPRECATION")
                val v = context.getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
                v.vibrate(VibrationEffect.createOneShot(millis, VibrationEffect.DEFAULT_AMPLITUDE))
            }
        } catch (_: Exception) {
            // Device may lack vibrator
        }
    }

    private fun playTone(tone: Int, durationMs: Int) {
        try {
            val tg = ToneGenerator(AudioManager.STREAM_MUSIC, 35)
            tg.startTone(tone, durationMs)
        } catch (_: Exception) {
            // Ignore audio focus failures
        }
    }
}
