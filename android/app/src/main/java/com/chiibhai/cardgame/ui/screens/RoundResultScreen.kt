package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.StopCircle
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun RoundResultScreen(
    ui: AppUiState,
    onContinueVote: () -> Unit,
    onEndVote: () -> Unit,
    onHostEndSession: () -> Unit,
    onSessionContinued: (String) -> Unit,
    onSessionEnded: () -> Unit
) {
    val gs = ui.gameState
    val winningTeam = gs?.game?.winningTeam ?: "A"
    var showEndConfirm by remember { mutableStateOf(false) }
    val isHost = ui.currentRoom?.hostUserId == ui.user?.id

    // React to vote resolution broadcast from backend
    LaunchedEffect(gs?.sessionStatus, gs?.game?.phase, ui.finalSummary) {
        val code = gs?.roomCode ?: return@LaunchedEffect
        if (gs.sessionStatus == "ACTIVE" && gs.game.phase != "ROUND_COMPLETE") {
            onSessionContinued(code)
        } else if (gs.sessionStatus == "COMPLETED" || ui.finalSummary != null) {
            onSessionEnded()
        }
    }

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
            Spacer(Modifier.height(10.dp))
            Icon(Icons.Default.EmojiEvents, contentDescription = null, tint = Gold, modifier = Modifier.size(64.dp))
            Text(
                "ROUND ${gs?.game?.roundNumber ?: 1} COMPLETE",
                color = TextMuted,
                fontSize = 13.sp,
                letterSpacing = 1.5.sp
            )
            Text(
                "TEAM $winningTeam WINS!",
                style = MaterialTheme.typography.displaySmall,
                color = if (winningTeam == "A") TeamABlue else TeamBAmber
            )
            LockedBadge()

            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(18.dp),
                color = DarkGreen.copy(alpha = 0.85f),
                border = BorderStroke(1.5.dp, Gold.copy(alpha = 0.45f))
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("Round Tricks", color = Gold, fontWeight = FontWeight.Bold)
                    ScoreRow("Team A", "${gs?.game?.teamATricks ?: 0} tricks", TeamABlue)
                    ScoreRow("Team B", "${gs?.game?.teamBTricks ?: 0} tricks", TeamBAmber)
                    HorizontalDivider(color = Gold.copy(alpha = 0.25f))
                    Text("Cumulative Session Score", color = Gold, fontWeight = FontWeight.Bold)
                    ScoreRow("Team A Rounds Won", "${gs?.teamARoundsWon ?: 0} (${gs?.teamATotalTricks ?: 0} tricks)", TeamABlue)
                    ScoreRow("Team B Rounds Won", "${gs?.teamBRoundsWon ?: 0} (${gs?.teamBTotalTricks ?: 0} tricks)", TeamBAmber)
                }
            }

            gs?.voting?.let { v ->
                Text(
                    "Votes — Continue: ${v.continueCount} • End: ${v.endCount} (of ${v.eligibleVoters} humans)",
                    color = TextMuted,
                    fontSize = 12.sp
                )
            }

            Spacer(Modifier.weight(1f))
            GoldButton(
                text = "CONTINUE GAME (Same Teams)",
                icon = Icons.Default.PlayArrow,
                onClick = onContinueVote,
                modifier = Modifier.fillMaxWidth()
            )
            GreenOutlinedButton(
                text = "END GAME (Vote to End)",
                icon = Icons.Default.StopCircle,
                borderColor = CardRed,
                onClick = { showEndConfirm = true },
                modifier = Modifier.fillMaxWidth()
            )
        }
    }

    if (showEndConfirm) {
        AlertDialog(
            onDismissRequest = { showEndConfirm = false },
            containerColor = DarkGreen,
            title = { Text("End Game Session?", color = Gold, fontWeight = FontWeight.Bold) },
            text = {
                Text(
                    "Majority vote decides whether the session ends (ties decided by the host). Bots do not vote.",
                    color = OffWhite
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        showEndConfirm = false
                        if (isHost) onHostEndSession() else onEndVote()
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = CardRed)
                ) {
                    Text(if (isHost) "End Session" else "Vote END", color = TextWhite)
                }
            },
            dismissButton = {
                TextButton(onClick = { showEndConfirm = false }) {
                    Text("Cancel", color = Gold)
                }
            }
        )
    }
}

@Composable
private fun ScoreRow(label: String, value: String, color: androidx.compose.ui.graphics.Color) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = color, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
        Text(value, color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 14.sp)
    }
}
