package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AddCircleOutline
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun CreateRoomScreen(
    ui: AppUiState,
    onBack: () -> Unit,
    onDismissError: () -> Unit,
    onCreate: (String) -> Unit
) {
    var difficulty by remember { mutableStateOf("MEDIUM") }

    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Create Private Room", onBack = onBack)
            if (ui.errorMessage != null) ErrorBanner(ui.errorMessage, onDismissError)

            Column(
                modifier = Modifier.fillMaxSize().padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Text("Default AI Bot Difficulty", color = Gold, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Text(
                    "Used if you fill empty seats with bots or if a friend disconnects mid-game.",
                    color = TextMuted,
                    fontSize = 13.sp
                )

                listOf(
                    "EASY" to "Random legal card selection — relaxed & casual",
                    "MEDIUM" to "Saves high cards, checks partner status, smart trump",
                    "HARD" to "Card counting, void inference & Monte Carlo strategy"
                ).forEach { (level, desc) ->
                    val selected = difficulty == level
                    Surface(
                        modifier = Modifier.fillMaxWidth().clickable { difficulty = level },
                        shape = RoundedCornerShape(14.dp),
                        color = if (selected) FeltHighlight else DarkGreen.copy(alpha = 0.72f),
                        border = BorderStroke(if (selected) 2.dp else 1.dp, if (selected) Gold else Gold.copy(alpha = 0.25f))
                    ) {
                        Column(modifier = Modifier.padding(16.dp)) {
                            Text(level, color = if (selected) Gold else OffWhite, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                            Text(desc, color = TextMuted, fontSize = 12.sp)
                        }
                    }
                }

                Spacer(Modifier.weight(1f))
                GoldButton(
                    text = if (ui.isLoading) "Creating Room..." else "Create Room & Open Lobby",
                    icon = Icons.Default.AddCircleOutline,
                    enabled = !ui.isLoading,
                    onClick = { onCreate(difficulty) },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        }
    }
}
