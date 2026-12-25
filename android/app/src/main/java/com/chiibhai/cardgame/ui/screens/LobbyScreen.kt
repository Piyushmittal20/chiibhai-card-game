package com.chiibhai.cardgame.ui.screens

import android.widget.Toast
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.data.RoomPlayerDto
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.utils.ShareUtils
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun LobbyScreen(
    roomCode: String,
    ui: AppUiState,
    onRefresh: () -> Unit,
    onSwitchTeam: (String, Int?, Int?) -> Unit,
    onAddBot: (String, String) -> Unit,
    onToggleReady: (Boolean) -> Unit,
    onStartGame: () -> Unit,
    onGameStarted: (String) -> Unit,
    onLeave: () -> Unit,
    onDismissError: () -> Unit
) {
    val context = LocalContext.current
    val room = ui.currentRoom
    val me = room?.players?.find { it.userId == ui.user?.id }
    val isHost = room?.hostUserId == ui.user?.id
    var botDiff by remember { mutableStateOf("MEDIUM") }

    LaunchedEffect(roomCode) { onRefresh() }

    // Auto-navigate non-host players into the game table as soon as host starts
    LaunchedEffect(room?.status, ui.gameState?.sessionStatus) {
        val code = room?.roomCode ?: roomCode
        if (room?.status == "PLAYING" && ui.gameState?.sessionStatus == "ACTIVE" && code.isNotBlank()) {
            onGameStarted(code)
        }
    }

    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar(
                title = "Room Lobby",
                onBack = onLeave,
                actions = {
                    IconButton(onClick = onRefresh) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh", tint = Gold)
                    }
                }
            )
            if (ui.errorMessage != null) ErrorBanner(ui.errorMessage, onDismissError)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 16.dp, vertical = 8.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                // Room Code Card + Copy / Share Invite
                Surface(
                    shape = RoundedCornerShape(18.dp),
                    color = DarkGreen.copy(alpha = 0.85f),
                    border = BorderStroke(1.5.dp, Gold)
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column {
                                Text("ROOM CODE", color = TextMuted, fontSize = 11.sp, letterSpacing = 1.sp)
                                Text(
                                    room?.roomCode ?: roomCode,
                                    color = Gold,
                                    fontSize = 30.sp,
                                    fontWeight = FontWeight.ExtraBold,
                                    letterSpacing = 4.sp
                                )
                            }
                            if (room?.teamsLocked == true) LockedBadge()
                            else Text(
                                "${room?.playerCount ?: 0}/4 Joined",
                                color = OffWhite,
                                fontWeight = FontWeight.Bold
                            )
                        }
                        Text("Host: ${room?.hostName ?: "—"} • Available Slots: ${room?.availableSlots ?: 4}", color = TextMuted, fontSize = 12.sp)
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                            GreenOutlinedButton(
                                text = "Copy Code",
                                icon = Icons.Default.ContentCopy,
                                onClick = {
                                    ShareUtils.copyRoomCode(context, room?.roomCode ?: roomCode)
                                    Toast.makeText(context, "Room code copied!", Toast.LENGTH_SHORT).show()
                                },
                                modifier = Modifier.weight(1f)
                            )
                            GoldButton(
                                text = "Share Invite",
                                icon = Icons.Default.Share,
                                onClick = {
                                    ShareUtils.shareRoomInvite(context, room?.roomCode ?: roomCode, room?.hostName ?: "Host")
                                },
                                modifier = Modifier.weight(1f)
                            )
                        }
                    }
                }

                // Team Selection Header
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Select Your Team (Partners sit opposite)", color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    if (isHost && (room?.availableSlots ?: 0) > 0) {
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            listOf("EASY", "MEDIUM", "HARD").forEach { d ->
                                FilterChip(
                                    selected = botDiff == d,
                                    onClick = { botDiff = d },
                                    label = { Text(d.take(1), fontSize = 10.sp) }
                                )
                            }
                        }
                    }
                }

                // Team A Column (Seats 0 & 2)
                TeamCard(
                    title = "TEAM A",
                    subtitle = "Seats 1 & 3 (Opposite Partners)",
                    accentColor = TeamABlue,
                    seats = listOf(0, 2),
                    players = room?.players ?: emptyList(),
                    isHost = isHost,
                    locked = room?.teamsLocked == true,
                    onJoinSeat = { seat -> onSwitchTeam("A", seat, null) },
                    onAddBot = { onAddBot("A", botDiff) }
                )

                // Team B Column (Seats 1 & 3)
                TeamCard(
                    title = "TEAM B",
                    subtitle = "Seats 2 & 4 (Opposite Partners)",
                    accentColor = TeamBAmber,
                    seats = listOf(1, 3),
                    players = room?.players ?: emptyList(),
                    isHost = isHost,
                    locked = room?.teamsLocked == true,
                    onJoinSeat = { seat -> onSwitchTeam("B", seat, null) },
                    onAddBot = { onAddBot("B", botDiff) }
                )
            }

            // Bottom Action Bar
            Surface(color = DarkGreen.copy(alpha = 0.94f), shadowElevation = 8.dp) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    if (me != null && !isHost) {
                        GreenOutlinedButton(
                            text = if (me.readyStatus) "Ready ✓" else "Mark Ready",
                            onClick = { onToggleReady(!me.readyStatus) },
                            modifier = Modifier.weight(1f)
                        )
                    }
                    if (isHost) {
                        val canStart = (room?.teamA?.size == 2 && room?.teamB?.size == 2 && room.playerCount == 4)
                        GoldButton(
                            text = if (canStart) "Start Game & Lock Teams" else "Need 4 Players (2 vs 2)",
                            icon = Icons.Default.PlayArrow,
                            enabled = canStart && !ui.isLoading,
                            onClick = onStartGame,
                            modifier = Modifier.weight(1f)
                        )
                    } else {
                        Box(modifier = Modifier.weight(1f).height(50.dp), contentAlignment = Alignment.Center) {
                            Text("Waiting for host to start...", color = TextMuted, fontSize = 13.sp)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TeamCard(
    title: String,
    subtitle: String,
    accentColor: Color,
    seats: List<Int>,
    players: List<RoomPlayerDto>,
    isHost: Boolean,
    locked: Boolean,
    onJoinSeat: (Int) -> Unit,
    onAddBot: () -> Unit
) {
    Surface(
        shape = RoundedCornerShape(16.dp),
        color = DarkGreen.copy(alpha = 0.78f),
        border = BorderStroke(1.5.dp, accentColor.copy(alpha = 0.65f))
    ) {
        Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Column {
                    Text(title, color = accentColor, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, letterSpacing = 1.sp)
                    Text(subtitle, color = TextMuted, fontSize = 11.sp)
                }
                val hasEmpty = seats.any { s -> players.none { it.playerSeat == s } }
                if (isHost && hasEmpty && !locked) {
                    TextButton(onClick = onAddBot) {
                        Icon(Icons.Default.SmartToy, contentDescription = null, tint = Gold, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(4.dp))
                        Text("Add Bot", color = Gold, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                    }
                }
            }

            seats.forEach { seat ->
                val occupant = players.find { it.playerSeat == seat }
                if (occupant != null) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        PlayerAvatar(
                            name = occupant.displayName,
                            team = occupant.team,
                            isBot = occupant.isBot,
                            isHost = occupant.isHost,
                            connectionStatus = occupant.connectionStatus,
                            size = 42.dp
                        )
                        Spacer(Modifier.width(12.dp))
                        Column(modifier = Modifier.weight(1f)) {
                            Text(occupant.displayName, color = OffWhite, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            Text(
                                buildString {
                                    append("Seat ${seat + 1}")
                                    if (occupant.isHost) append(" • Host")
                                    if (occupant.isBot) append(" • AI Bot")
                                },
                                color = TextMuted,
                                fontSize = 11.sp
                            )
                        }
                        if (occupant.readyStatus) {
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = SuccessGreen.copy(alpha = 0.2f),
                                border = BorderStroke(1.dp, SuccessGreen)
                            ) {
                                Text("READY", color = SuccessGreen, fontSize = 10.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp))
                            }
                        }
                    }
                } else {
                    Surface(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(50.dp)
                            .then(if (!locked) Modifier.clickable { onJoinSeat(seat) } else Modifier),
                        shape = RoundedCornerShape(12.dp),
                        color = DeepGreen.copy(alpha = 0.55f),
                        border = BorderStroke(1.dp, accentColor.copy(alpha = 0.3f))
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.Center
                        ) {
                            Icon(Icons.Default.PersonAdd, contentDescription = null, tint = accentColor, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text(
                                if (locked) "Empty Seat" else "Tap to Join Seat ${seat + 1} ($title)",
                                color = TextMuted,
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Medium
                            )
                        }
                    }
                }
            }
        }
    }
}
