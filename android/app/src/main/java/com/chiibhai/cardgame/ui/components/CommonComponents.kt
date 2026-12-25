package com.chiibhai.cardgame.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.theme.*

@Composable
fun TableBackground(modifier: Modifier = Modifier, content: @Composable BoxScope.() -> Unit) {
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(
                Brush.radialGradient(
                    colors = listOf(FeltHighlight, DeepGreen, DarkGreen),
                    radius = 1200f
                )
            ),
        content = content
    )
}

@Composable
fun BrandLogo(compact: Boolean = false) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Box(
            modifier = Modifier
                .size(if (compact) 48.dp else 88.dp)
                .shadow(10.dp, CircleShape)
                .clip(CircleShape)
                .background(Brush.linearGradient(listOf(Gold, GoldDark)))
                .padding(3.dp)
                .clip(CircleShape)
                .background(DarkGreen),
            contentAlignment = Alignment.Center
        ) {
            Text(
                text = "♠",
                color = Gold,
                fontSize = if (compact) 26.sp else 48.sp,
                fontWeight = FontWeight.Bold
            )
        }
        if (!compact) {
            Spacer(Modifier.height(12.dp))
            Text(
                text = "CHII BHAI",
                style = MaterialTheme.typography.displaySmall,
                color = Gold,
                fontFamily = FontFamily.SansSerif,
                fontWeight = FontWeight.Bold,
                letterSpacing = 2.sp
            )
            Text(
                text = "COURT PIECE • MULTIPLAYER",
                fontSize = 11.sp,
                color = TextMuted,
                letterSpacing = 2.sp,
                fontWeight = FontWeight.Medium
            )
        }
    }
}

@Composable
fun GoldButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    icon: ImageVector? = null
) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.height(52.dp),
        shape = RoundedCornerShape(14.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = Gold,
            contentColor = DarkGreen,
            disabledContainerColor = Gold.copy(alpha = 0.35f),
            disabledContentColor = DarkGreen.copy(alpha = 0.6f)
        ),
        elevation = ButtonDefaults.buttonElevation(defaultElevation = 4.dp)
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, modifier = Modifier.size(19.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, fontWeight = FontWeight.Bold, fontSize = 15.sp, letterSpacing = 0.5.sp)
    }
}

@Composable
fun GreenOutlinedButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    borderColor: Color = Gold
) {
    OutlinedButton(
        onClick = onClick,
        enabled = enabled,
        modifier = modifier.height(50.dp),
        shape = RoundedCornerShape(14.dp),
        border = BorderStroke(1.5.dp, if (enabled) borderColor else borderColor.copy(alpha = 0.35f)),
        colors = ButtonDefaults.outlinedButtonColors(
            containerColor = DarkGreen.copy(alpha = 0.55f),
            contentColor = OffWhite
        )
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = Gold, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
    }
}

@Composable
fun ChiiBhaiTopBar(title: String, onBack: (() -> Unit)? = null, actions: @Composable RowScope.() -> Unit = {}) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .statusBarsPadding()
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (onBack != null) {
            IconButton(onClick = onBack) {
                Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back", tint = Gold)
            }
        } else {
            Spacer(Modifier.width(8.dp))
        }
        Text(
            text = title,
            style = MaterialTheme.typography.titleLarge,
            color = OffWhite,
            modifier = Modifier.weight(1f),
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        actions()
    }
}

@Composable
fun PlayerAvatar(
    name: String,
    team: String,
    isBot: Boolean = false,
    isHost: Boolean = false,
    isCurrentTurn: Boolean = false,
    connectionStatus: String = "ONLINE",
    size: Dp = 44.dp
) {
    val ringColor = when {
        isCurrentTurn -> Gold
        team == "A" -> TeamABlue
        else -> TeamBAmber
    }
    val statusColor = when (connectionStatus) {
        "ONLINE" -> SuccessGreen
        "BOT" -> Gold
        "RECONNECTING" -> Color(0xFFFFB74D)
        else -> LockedRed
    }
    val initials = name.trim().split(" ").take(2).mapNotNull { it.firstOrNull()?.uppercaseChar() }.joinToString("").ifEmpty { "P" }

    Box(modifier = Modifier.size(size)) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .clip(CircleShape)
                .background(DarkGreen)
                .border(if (isCurrentTurn) 3.dp else 2.dp, ringColor, CircleShape),
            contentAlignment = Alignment.Center
        ) {
            if (isBot) {
                Icon(Icons.Default.SmartToy, contentDescription = "Bot", tint = Gold, modifier = Modifier.size(size * 0.55f))
            } else {
                Text(initials, color = OffWhite, fontWeight = FontWeight.Bold, fontSize = (size.value * 0.34f).sp)
            }
        }
        // Online/status dot
        Box(
            modifier = Modifier
                .size(11.dp)
                .align(Alignment.BottomEnd)
                .clip(CircleShape)
                .background(statusColor)
                .border(1.5.dp, DarkGreen, CircleShape)
        )
        if (isHost) {
            Icon(
                Icons.Default.Star,
                contentDescription = "Host",
                tint = Gold,
                modifier = Modifier
                    .size(15.dp)
                    .align(Alignment.TopEnd)
                    .clip(CircleShape)
                    .background(DarkGreen)
            )
        }
    }
}

@Composable
fun LockedBadge() {
    Row(
        modifier = Modifier
            .clip(RoundedCornerShape(20.dp))
            .background(LockedRed.copy(alpha = 0.9f))
            .padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(Icons.Default.Lock, contentDescription = "Locked", tint = TextWhite, modifier = Modifier.size(13.dp))
        Spacer(Modifier.width(4.dp))
        Text("TEAMS LOCKED", color = TextWhite, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp)
    }
}

@Composable
fun ErrorBanner(message: String, onDismiss: () -> Unit) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 6.dp),
        shape = RoundedCornerShape(12.dp),
        color = CardRed.copy(alpha = 0.92f)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(message, color = TextWhite, fontSize = 13.sp, modifier = Modifier.weight(1f))
            TextButton(onClick = onDismiss) {
                Text("OK", color = OffWhite, fontWeight = FontWeight.Bold)
            }
        }
    }
}
