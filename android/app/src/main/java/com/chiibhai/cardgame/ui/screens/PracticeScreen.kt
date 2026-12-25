package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.SmartToy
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
fun PracticeScreen(
    ui: AppUiState,
    onBack: () -> Unit,
    onDismissError: () -> Unit,
    onStartPractice: (String) -> Unit
) {
    var difficulty by remember { mutableStateOf("MEDIUM") }

    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Practice with Bots", onBack = onBack)
            if (ui.errorMessage != null) ErrorBanner(ui.errorMessage, onDismissError)

            Column(
                modifier = Modifier.fillMaxSize().padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.SmartToy, contentDescription = null, tint = Gold, modifier = Modifier.size(30.dp))
                    Spacer(Modifier.width(10.dp))
                    Text("Play Solo with 3 Fair AI Bots", color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                }
                Text(
                    "Uses the exact same server-authoritative Court Piece rules as online multiplayer. Bots never peek at hidden cards.",
                    color = TextMuted,
                    fontSize = 13.sp
                )

                listOf(
                    "EASY" to "Beginner friendly — random legal plays",
                    "MEDIUM" to "Balanced — tracks partner & conserves trump",
                    "HARD" to "Expert — card counting, void inference & Monte Carlo"
                ).forEach { (level, desc) ->
                    val selected = difficulty == level
                    Surface(
                        modifier = Modifier.fillMaxWidth().clickable { difficulty = level },
                        shape = RoundedCornerShape(14.dp),
                        color = if (selected) FeltHighlight else DarkGreen.copy(alpha = 0.72f),
                        border = BorderStroke(if (selected) 2.dp else 1.dp, if (selected) Gold else Gold.copy(alpha = 0.25f))
                    ) {
                        Column(modifier = Modifier.padding(16.dp)) {
                            Text(level, color = if (selected) Gold else OffWhite, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                            Text(desc, color = TextMuted, fontSize = 12.sp)
                        }
                    }
                }

                Spacer(Modifier.weight(1f))
                GoldButton(
                    text = if (ui.isLoading) "Dealing Cards..." else "Start Practice Match",
                    icon = Icons.Default.PlayArrow,
                    enabled = !ui.isLoading,
                    onClick = { onStartPractice(difficulty) },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        }
    }
}
