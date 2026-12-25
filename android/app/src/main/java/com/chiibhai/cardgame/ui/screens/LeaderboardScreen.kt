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
import com.chiibhai.cardgame.ui.components.PlayerAvatar
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun LeaderboardScreen(ui: AppUiState, onBack: () -> Unit) {
    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Leaderboard", onBack = onBack)
            if (ui.leaderboard.isEmpty()) {
                Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text("No players ranked yet.", color = TextMuted)
                }
            } else {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    items(ui.leaderboard) { entry ->
                        Surface(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(14.dp),
                            color = DarkGreen.copy(alpha = 0.82f),
                            border = BorderStroke(1.dp, if (entry.rank <= 3) Gold else Gold.copy(alpha = 0.25f))
                        ) {
                            Row(
                                modifier = Modifier.padding(14.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    "#${entry.rank}",
                                    color = if (entry.rank <= 3) Gold else TextMuted,
                                    fontWeight = FontWeight.ExtraBold,
                                    fontSize = 18.sp,
                                    modifier = Modifier.width(38.dp)
                                )
                                PlayerAvatar(entry.displayName, if (entry.rank % 2 == 1) "A" else "B", size = 38.dp)
                                Spacer(Modifier.width(12.dp))
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(entry.displayName, color = OffWhite, fontWeight = FontWeight.SemiBold)
                                    Text("${entry.gamesWon}W / ${entry.gamesPlayed}G • ${entry.roundsWon} rounds • ${entry.tricksWon} tricks", color = TextMuted, fontSize = 11.sp)
                                }
                                Text("${entry.winPercentage.toInt()}%", color = Gold, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}
