package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.LockOpen
import androidx.compose.material.icons.filled.MilitaryTech
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun FinalResultScreen(
    ui: AppUiState,
    onReturnLobby: () -> Unit,
    onHome: () -> Unit
) {
    val summary = ui.finalSummary
    val winner = summary?.winningTeam

    TableBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
            Icon(Icons.Default.MilitaryTech, contentDescription = null, tint = Gold, modifier = Modifier.size(72.dp))
            Text("FINAL SESSION RESULTS", color = TextMuted, fontSize = 12.sp, letterSpacing = 1.5.sp)
            Text(
                when (winner) {
                    "A" -> "TEAM A CHAMPION!"
                    "B" -> "TEAM B CHAMPION!"
                    else -> "IT'S A TIE!"
                },
                style = MaterialTheme.typography.headlineMedium,
                color = Gold
            )

            Surface(
                shape = RoundedCornerShape(20.dp),
                color = SuccessGreen.copy(alpha = 0.2f),
                border = BorderStroke(1.dp, SuccessGreen)
            ) {
                Row(modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.LockOpen, contentDescription = null, tint = SuccessGreen, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("TEAMS UNLOCKED FOR NEXT SESSION", color = SuccessGreen, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                }
            }

            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(18.dp),
                color = DarkGreen.copy(alpha = 0.85f),
                border = BorderStroke(1.5.dp, Gold.copy(alpha = 0.4f))
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    ResultMetric("Total Rounds Played", "${summary?.roundsPlayed ?: 0}")
                    ResultMetric("Team A Rounds Won", "${summary?.teamARoundsWon ?: 0}")
                    ResultMetric("Team B Rounds Won", "${summary?.teamBRoundsWon ?: 0}")
                    ResultMetric("Team A Total Tricks", "${summary?.teamATotalTricks ?: 0}")
                    ResultMetric("Team B Total Tricks", "${summary?.teamBTotalTricks ?: 0}")
                }
            }

            Spacer(Modifier.weight(1f))
            GoldButton(
                text = "Return to Lobby",
                onClick = onReturnLobby,
                modifier = Modifier.fillMaxWidth()
            )
            GreenOutlinedButton(
                text = "Back to Home",
                icon = Icons.Default.Home,
                onClick = onHome,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

@Composable
private fun ResultMetric(label: String, value: String) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = TextMuted, fontSize = 14.sp)
        Text(value, color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 15.sp)
    }
}
