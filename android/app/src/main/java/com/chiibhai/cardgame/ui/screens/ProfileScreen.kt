package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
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
fun ProfileScreen(
    ui: AppUiState,
    onBack: () -> Unit,
    onLogout: () -> Unit
) {
    val profile = ui.profile
    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Player Profile", onBack = onBack)
            Column(
                modifier = Modifier.fillMaxSize().padding(20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                PlayerAvatar(
                    name = profile?.displayName ?: ui.user?.displayName ?: "P",
                    team = "A",
                    size = 86.dp
                )
                Text(
                    profile?.displayName ?: ui.user?.displayName ?: "Player",
                    style = MaterialTheme.typography.headlineMedium,
                    color = OffWhite
                )
                Text(profile?.email ?: ui.user?.email ?: "", color = TextMuted, fontSize = 14.sp)

                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(18.dp),
                    color = DarkGreen.copy(alpha = 0.8f),
                    border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
                ) {
                    Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("Account Summary", color = Gold, fontWeight = FontWeight.Bold)
                        ProfileRow("Games Played", "${ui.stats?.gamesPlayed ?: 0}")
                        ProfileRow("Games Won", "${ui.stats?.gamesWon ?: 0}")
                        ProfileRow("Rounds Won", "${ui.stats?.roundsWon ?: 0}")
                        ProfileRow("Total Tricks Won", "${ui.stats?.tricksWon ?: 0}")
                        ProfileRow("Win Percentage", "${ui.stats?.winPercentage ?: 0.0}%")
                    }
                }

                Spacer(Modifier.weight(1f))
                Button(
                    onClick = onLogout,
                    modifier = Modifier.fillMaxWidth().height(52.dp),
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = CardRed, contentColor = TextWhite)
                ) {
                    Icon(Icons.AutoMirrored.Filled.Logout, contentDescription = null)
                    Spacer(Modifier.width(8.dp))
                    Text("Log Out", fontWeight = FontWeight.Bold, fontSize = 15.sp)
                }
            }
        }
    }
}

@Composable
private fun ProfileRow(label: String, value: String) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = TextMuted, fontSize = 14.sp)
        Text(value, color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 14.sp)
    }
}
