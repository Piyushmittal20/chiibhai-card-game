package com.chiibhai.cardgame.ui.components

import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.data.CardDto
import com.chiibhai.cardgame.ui.theme.*

fun suitSymbol(suit: String?): String = when (suit?.uppercase()) {
    "SPADES" -> "♠"
    "HEARTS" -> "♥"
    "DIAMONDS" -> "♦"
    "CLUBS" -> "♣"
    else -> "?"
}

fun suitColor(suit: String?): Color = when (suit?.uppercase()) {
    "HEARTS", "DIAMONDS" -> CardRed
    else -> Color(0xFF1A1F1D)
}

@Composable
fun PlayingCardView(
    card: CardDto,
    modifier: Modifier = Modifier,
    width: Dp = 62.dp,
    height: Dp = 88.dp,
    isLegal: Boolean = true,
    isSelected: Boolean = false,
    isWinner: Boolean = false,
    isTrump: Boolean = false,
    onClick: (() -> Unit)? = null
) {
    val liftY by animateDpAsState(targetValue = if (isSelected) (-14).dp else 0.dp, label = "cardLift")
    val scale by animateFloatAsState(targetValue = if (isWinner) 1.09f else if (isSelected) 1.05f else 1f, label = "cardScale")
    val borderColor = when {
        isWinner -> Gold
        isSelected -> Gold
        isTrump && isLegal -> Gold.copy(alpha = 0.7f)
        else -> Color(0xFFD5CCB8)
    }
    val ink = if (card.isRed) CardRed else Color(0xFF18221F)

    Surface(
        modifier = modifier
            .offset(y = liftY)
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .width(width)
            .height(height)
            .alpha(if (isLegal) 1f else 0.48f)
            .shadow(if (isSelected || isWinner) 10.dp else 4.dp, RoundedCornerShape(9.dp))
            .then(
                if (onClick != null && isLegal) Modifier.clickable(onClick = onClick)
                else Modifier
            ),
        shape = RoundedCornerShape(9.dp),
        color = OffWhite,
        border = BorderStroke(if (isSelected || isWinner) 2.5.dp else 1.dp, borderColor)
    ) {
        Box(modifier = Modifier.fillMaxSize().padding(4.dp)) {
            Column(modifier = Modifier.align(Alignment.TopStart), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(card.rank, color = ink, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, lineHeight = 14.sp)
                Text(card.symbol, color = ink, fontSize = 11.sp, lineHeight = 12.sp)
            }
            Text(
                text = card.symbol,
                color = ink,
                fontSize = (width.value * 0.42f).sp,
                modifier = Modifier.align(Alignment.Center)
            )
            Column(modifier = Modifier.align(Alignment.BottomEnd), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(card.symbol, color = ink, fontSize = 10.sp, lineHeight = 11.sp)
                Text(card.rank, color = ink, fontSize = 11.sp, fontWeight = FontWeight.Bold, lineHeight = 12.sp)
            }
            if (isTrump) {
                Text(
                    "★",
                    color = GoldDark,
                    fontSize = 9.sp,
                    modifier = Modifier.align(Alignment.TopEnd)
                )
            }
        }
    }
}

@Composable
fun CardBackMini(modifier: Modifier = Modifier, count: Int? = null) {
    Surface(
        modifier = modifier.size(width = 30.dp, height = 42.dp),
        shape = RoundedCornerShape(5.dp),
        color = DeepGreen,
        border = BorderStroke(1.2.dp, Gold)
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(3.dp)
                .background(DarkGreen, RoundedCornerShape(3.dp)),
            contentAlignment = Alignment.Center
        ) {
            Text(
                text = count?.toString() ?: "♠",
                color = Gold,
                fontSize = if (count != null) 12.sp else 14.sp,
                fontWeight = FontWeight.Bold
            )
        }
    }
}

@Composable
fun TrumpSuitBadge(trumpSuit: String?) {
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = DarkGreen.copy(alpha = 0.88f),
        border = BorderStroke(1.5.dp, Gold)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("TRUMP", color = TextMuted, fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
            Spacer(Modifier.width(6.dp))
            if (trumpSuit != null) {
                Box(
                    modifier = Modifier
                        .size(22.dp)
                        .background(OffWhite, RoundedCornerShape(6.dp)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = suitSymbol(trumpSuit),
                        color = suitColor(trumpSuit),
                        fontSize = 15.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            } else {
                Text("—", color = Gold, fontWeight = FontWeight.Bold)
            }
        }
    }
}
