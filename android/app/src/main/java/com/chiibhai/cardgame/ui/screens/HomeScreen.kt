package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun HomeScreen(
    ui: AppUiState,
    onCreateRoom: () -> Unit,
    onJoinRoom: () -> Unit,
    onPractice: () -> Unit,
    onProfile: () -> Unit,
    onStats: () -> Unit,
    onHistory: () -> Unit,
    onLeaderboard: () -> Unit,
    onSettings: () -> Unit
) {
    TableBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Header: Brand + Player Avatar
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    BrandLogo(compact = true)
                    Spacer(Modifier.width(10.dp))
                    Column {
                        Text(
                            "CHII BHAI",
                            fontFamily = FontFamily.SansSerif,
                            fontWeight = FontWeight.Bold,
                            fontSize = 20.sp,
                            color = Gold,
                            letterSpacing = 1.2.sp
                        )
                        Text("Court Piece • Online", color = TextMuted, fontSize = 11.sp)
                    }
                }
                Row(
                    modifier = Modifier.clickable(onClick = onProfile),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(horizontalAlignment = Alignment.End) {
                        Text(
                            ui.user?.displayName ?: "Player",
                            color = OffWhite,
                            fontWeight = FontWeight.SemiBold,
                            fontSize = 13.sp
                        )
                        Text("View Profile", color = Gold, fontSize = 11.sp)
                    }
                    Spacer(Modifier.width(8.dp))
                    PlayerAvatar(name = ui.user?.displayName ?: "P", team = "A", size = 42.dp)
                }
            }

            // Hero Card: Play with Friends
            Surface(
                shape = RoundedCornerShape(20.dp),
                color = DarkGreen.copy(alpha = 0.85f),
                border = BorderStroke(1.5.dp, Gold.copy(alpha = 0.65f))
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Groups, contentDescription = null, tint = Gold)
                        Spacer(Modifier.width(8.dp))
                        Text("Play with Friends", style = MaterialTheme.typography.titleLarge, color = Gold)
                    }
                    Text(
                        "Create a private 4-player room, form Team A & Team B, invite friends with a room code, and play Court Piece live.",
                        color = TextMuted,
                        fontSize = 13.sp
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                        GoldButton(
                            text = "Create Room",
                            icon = Icons.Default.AddCircleOutline,
                            onClick = onCreateRoom,
                            modifier = Modifier.weight(1f)
                        )
                        GreenOutlinedButton(
                            text = "Join Room",
                            icon = Icons.Default.MeetingRoom,
                            onClick = onJoinRoom,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }

            // Practice with Bots card
            Surface(
                shape = RoundedCornerShape(18.dp),
                color = DeepGreen.copy(alpha = 0.9f),
                border = BorderStroke(1.dp, Gold.copy(alpha = 0.4f)),
                modifier = Modifier.fillMaxWidth().clickable(onClick = onPractice)
            ) {
                Row(
                    modifier = Modifier.padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(Icons.Default.SmartToy, contentDescription = null, tint = Gold, modifier = Modifier.size(34.dp))
                    Spacer(Modifier.width(14.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text("Practice with Bots", style = MaterialTheme.typography.titleMedium, color = OffWhite)
                        Text("1 human + 3 AI bots (Easy • Medium • Hard)", color = TextMuted, fontSize = 12.sp)
                    }
                    Icon(Icons.Default.ChevronRight, contentDescription = null, tint = Gold)
                }
            }

            // Quick Stats Strip
            ui.stats?.let { st ->
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    MiniStatTile("Games", st.gamesPlayed.toString(), Modifier.weight(1f))
                    MiniStatTile("Rounds Won", st.roundsWon.toString(), Modifier.weight(1f))
                    MiniStatTile("Tricks", st.tricksWon.toString(), Modifier.weight(1f))
                    MiniStatTile("Win %", "${st.winPercentage.toInt()}%", Modifier.weight(1f))
                }
            }

            // Menu Grid
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                HomeGridTile("Player\nStatistics", Icons.Default.BarChart, onStats, Modifier.weight(1f))
                HomeGridTile("Match\nHistory", Icons.Default.History, onHistory, Modifier.weight(1f))
            }
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                HomeGridTile("Leaderboard", Icons.Default.EmojiEvents, onLeaderboard, Modifier.weight(1f))
                HomeGridTile("Settings", Icons.Default.Settings, onSettings, Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun MiniStatTile(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        color = DarkGreen.copy(alpha = 0.72f),
        border = BorderStroke(1.dp, Gold.copy(alpha = 0.25f))
    ) {
        Column(
            modifier = Modifier.padding(vertical = 10.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(value, color = Gold, fontWeight = FontWeight.Bold, fontSize = 18.sp)
            Text(label, color = TextMuted, fontSize = 10.sp)
        }
    }
}

@Composable
private fun HomeGridTile(title: String, icon: ImageVector, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier.height(92.dp).clickable(onClick = onClick),
        shape = RoundedCornerShape(16.dp),
        color = DarkGreen.copy(alpha = 0.78f),
        border = BorderStroke(1.dp, Gold.copy(alpha = 0.3f))
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            Icon(icon, contentDescription = null, tint = Gold, modifier = Modifier.size(24.dp))
            Text(title, color = OffWhite, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, lineHeight = 16.sp)
        }
    }
}
