package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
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
fun MatchHistoryScreen(ui: AppUiState, onBack: () -> Unit) {
    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Match History", onBack = onBack)
            if (ui.history.isEmpty()) {
                Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text("No completed matches yet. Play your first game!", color = TextMuted)
                }
            } else {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    items(ui.history) { item ->
                        Surface(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(16.dp),
                            color = DarkGreen.copy(alpha = 0.82f),
                            border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
                        ) {
                            Row(
                                modifier = Modifier.padding(16.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text("Room ${item.roomCode} • Team ${item.myTeam ?: "-"}", color = OffWhite, fontWeight = FontWeight.Bold)
                                    Text("Rounds: A ${item.teamARoundsWon} – ${item.teamBRoundsWon} B • ${item.roundsPlayed} played", color = TextMuted, fontSize = 12.sp)
                                    Text("Tricks: A ${item.teamATotalTricks} – ${item.teamBTotalTricks} B", color = TextMuted, fontSize = 11.sp)
                                }
                                val badgeColor = when (item.won) {
                                    true -> SuccessGreen
                                    false -> CardRed
                                    null -> Gold
                                }
                                Text(
                                    when (item.won) {
                                        true -> "WON"
                                        false -> "LOST"
                                        null -> item.status
                                    },
                                    color = badgeColor,
                                    fontWeight = FontWeight.ExtraBold,
                                    fontSize = 13.sp
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
