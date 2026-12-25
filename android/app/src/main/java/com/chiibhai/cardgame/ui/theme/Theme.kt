package com.chiibhai.cardgame.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

// Exact CHII BHAI Premium Card-Table Palette
val DeepGreen = Color(0xFF0B392D)
val DarkGreen = Color(0xFF062A22)
val FeltHighlight = Color(0xFF13503F)
val Gold = Color(0xFFE4BD70)
val GoldDark = Color(0xFFB98E3E)
val OffWhite = Color(0xFFFFF9ED)
val CardRed = Color(0xFFD94A4A)
val TextWhite = Color(0xFFFFFFFF)
val TextMuted = Color(0xFFB8CFC6)
val TeamABlue = Color(0xFF4BA3E3)
val TeamBAmber = Color(0xFFE88D4F)
val SuccessGreen = Color(0xFF49C781)
val LockedRed = Color(0xFFD9534F)

private val ChiiBhaiDarkScheme = darkColorScheme(
    primary = Gold,
    onPrimary = DarkGreen,
    secondary = DeepGreen,
    onSecondary = TextWhite,
    tertiary = TeamABlue,
    background = DarkGreen,
    onBackground = TextWhite,
    surface = DeepGreen,
    onSurface = TextWhite,
    surfaceVariant = FeltHighlight,
    onSurfaceVariant = TextMuted,
    error = CardRed,
    onError = TextWhite
)

private val ChiiBhaiTypography = Typography(
    displaySmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Bold,
        fontSize = 32.sp,
        letterSpacing = (-0.5).sp,
        color = Gold
    ),
    headlineMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 23.sp,
        letterSpacing = (-0.3).sp,
        color = TextWhite
    ),
    titleLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 18.sp,
        letterSpacing = (-0.15).sp,
        color = TextWhite
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 15.sp,
        color = TextWhite
    ),
    bodyLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        color = TextWhite
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 13.sp,
        color = TextMuted
    ),
    labelLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 14.sp,
        letterSpacing = 0.1.sp
    )
)

@Composable
fun ChiiBhaiTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = ChiiBhaiDarkScheme,
        typography = ChiiBhaiTypography,
        content = content
    )
}
