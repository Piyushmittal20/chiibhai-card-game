package com.chiibhai.cardgame.ui.screens

import androidx.compose.animation.core.*
import androidx.compose.foundation.layout.*
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.scale
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.BrandLogo
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.Gold
import com.chiibhai.cardgame.ui.theme.TextMuted
import kotlinx.coroutines.delay

@Composable
fun SplashScreen(
    isCheckingSession: Boolean,
    isLoggedIn: Boolean,
    onNavigateHome: () -> Unit,
    onNavigateLogin: () -> Unit
) {
    val scale = remember { Animatable(0.75f) }
    var animDone by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        scale.animateTo(
            targetValue = 1f,
            animationSpec = spring(dampingRatio = Spring.DampingRatioMediumBouncy, stiffness = Spring.StiffnessLow)
        )
        delay(650)
        animDone = true
    }

    LaunchedEffect(animDone, isCheckingSession, isLoggedIn) {
        if (animDone && !isCheckingSession) {
            if (isLoggedIn) onNavigateHome() else onNavigateLogin()
        }
    }

    TableBackground {
        Column(
            modifier = Modifier.align(Alignment.Center),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Box(modifier = Modifier.scale(scale.value)) {
                BrandLogo()
            }
            Spacer(Modifier.height(34.dp))
            CircularProgressIndicator(color = Gold, strokeWidth = 2.5.dp, modifier = Modifier.size(28.dp))
            Spacer(Modifier.height(10.dp))
            Text("Preparing the card table...", color = TextMuted, fontSize = 12.sp)
        }
    }
}
