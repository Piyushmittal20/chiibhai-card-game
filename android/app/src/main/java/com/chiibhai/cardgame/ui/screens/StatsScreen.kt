package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.ChiiBhaiTopBar
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun StatsScreen(ui: AppUiState, onBack: () -> Unit) {
    val st = ui.stats
    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Player Statistics", onBack = onBack)
            Column(
                modifier = Modifier.fillMaxSize().padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                StatBigCard("Win Rate", "${st?.winPercentage ?: 0.0}%", Gold)
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                    StatSmallCard("Games Played", "${st?.gamesPlayed ?: 0}", Modifier.weight(1f))
                    StatSmallCard("Games Won", "${st?.gamesWon ?: 0}", Modifier.weight(1f))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
                    StatSmallCard("Rounds Won", "${st?.roundsWon ?: 0}", Modifier.weight(1f))
                    StatSmallCard("Total Tricks", "${st?.tricksWon ?: 0}", Modifier.weight(1f))
                }
            }
        }
    }
}

@Composable
private fun StatBigCard(label: String, value: String, color: androidx.compose.ui.graphics.Color) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        color = DarkGreen.copy(alpha = 0.85f),
        border = BorderStroke(1.5.dp, color)
    ) {
        Column(modifier = Modifier.padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(value, color = color, fontWeight = FontWeight.ExtraBold, fontSize = 42.sp)
            Text(label, color = TextMuted, fontSize = 14.sp)
        }
    }
}

@Composable
private fun StatSmallCard(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(16.dp),
        color = DarkGreen.copy(alpha = 0.8f),
        border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
    ) {
        Column(modifier = Modifier.padding(18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(value, color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 26.sp)
            Text(label, color = TextMuted, fontSize = 12.sp)
        }
    }
}
