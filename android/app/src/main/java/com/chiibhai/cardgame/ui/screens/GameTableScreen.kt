package com.chiibhai.cardgame.ui.screens

import android.content.res.Configuration
import androidx.compose.animation.*
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ChatBubbleOutline
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.EmojiEmotions
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.data.CardDto
import com.chiibhai.cardgame.data.GamePlayerRosterDto
import com.chiibhai.cardgame.data.GameStateViewDto
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun GameTableScreen(
    roomCode: String,
    ui: AppUiState,
    onRefresh: () -> Unit,
    onSelectTrump: (String) -> Unit,
    onCardClick: (CardDto) -> Unit,
    onSendReaction: (String) -> Unit,
    onSendChat: (String) -> Unit,
    onRoundComplete: () -> Unit,
    onLeave: () -> Unit,
    onDismissError: () -> Unit
) {
    val gs = ui.gameState
    val isLandscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
    var showReactions by remember { mutableStateOf(false) }
    var showQuickChat by remember { mutableStateOf(false) }
    var lastShownTrickNum by remember { mutableIntStateOf(0) }
    var heldTrick by remember { mutableStateOf<com.chiibhai.cardgame.data.CompletedTrickDto?>(null) }

    LaunchedEffect(roomCode) { onRefresh() }

    LaunchedEffect(gs?.game?.tricksPlayed) {
        if ((gs?.game?.tricksPlayed ?: 0) == 0) {
            lastShownTrickNum = 0
            heldTrick = null
        }
    }

    // Hold all 4 cards of a completed trick on screen for 1.5 seconds
    LaunchedEffect(gs?.game?.lastCompletedTrick?.trickNumber) {
        val lt = gs?.game?.lastCompletedTrick ?: return@LaunchedEffect
        if (lt.trickNumber > lastShownTrickNum) {
            lastShownTrickNum = lt.trickNumber
            heldTrick = lt
            kotlinx.coroutines.delay(1500L)
            heldTrick = null
            if (gs.game.phase == "ROUND_COMPLETE") {
                onRoundComplete()
            }
        }
    }

    LaunchedEffect(gs?.game?.phase, heldTrick) {
        if (gs?.game?.phase == "ROUND_COMPLETE" && heldTrick == null) {
            onRoundComplete()
        }
    }

    TableBackground {
        if (gs == null) {
            Column(
                modifier = Modifier.align(Alignment.Center),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                CircularProgressIndicator(color = Gold)
                Spacer(Modifier.height(10.dp))
                Text("Loading game table...", color = TextMuted)
            }
            return@TableBackground
        }

        val mySeat = gs.game.mySeat ?: 0
        val playerAtOffset = { offset: Int ->
            val seat = (mySeat + offset) % 4
            gs.players.find { it.playerSeat == seat }
        }
        val partner = playerAtOffset(2)   // Opposite (Top)
        val leftOpp = playerAtOffset(1)   // Left opponent
        val rightOpp = playerAtOffset(3)  // Right opponent
        val me = playerAtOffset(0)        // Bottom (Current player)

        val isHoldingTrick = heldTrick != null
        val isMyTrumpTurn = !isHoldingTrick && gs.game.phase == "TRUMP_SELECTION" && gs.game.trumpSelectorSeat == mySeat
        val isMyPlayTurn = !isHoldingTrick && gs.game.phase == "PLAYING" && gs.game.currentTurnSeat == mySeat

        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
        ) {
            // Top Score & Trump Bar
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(DarkGreen.copy(alpha = 0.85f))
                    .padding(horizontal = 12.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    IconButton(onClick = onLeave, modifier = Modifier.size(30.dp)) {
                        Icon(Icons.Default.Close, contentDescription = "Leave", tint = TextMuted)
                    }
                    ScorePill("A", gs.game.teamATricks, gs.teamARoundsWon, TeamABlue)
                    ScorePill("B", gs.game.teamBTricks, gs.teamBRoundsWon, TeamBAmber)
                }

                TrumpSuitBadge(gs.game.trumpSuit)

                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (!isLandscape && gs.teamsLocked) {
                        LockedBadge()
                    } else {
                        Text("R${gs.game.roundNumber} • ${gs.game.tricksRemaining} left", color = TextMuted, fontSize = 11.sp)
                    }
                    IconButton(onClick = onRefresh, modifier = Modifier.size(28.dp)) {
                        Icon(Icons.Default.Refresh, contentDescription = "Sync", tint = Gold, modifier = Modifier.size(18.dp))
                    }
                }
            }

            if (ui.errorMessage != null) ErrorBanner(ui.errorMessage, onDismissError)

            // Main Table Arena
            Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
                // Top Seat: Teammate (Opposite)
                partner?.let { p ->
                    SeatBadge(
                        player = p,
                        cardCount = gs.game.handCounts[p.playerSeat.toString()] ?: 0,
                        isTurn = gs.game.currentTurnSeat == p.playerSeat,
                        modifier = Modifier.align(Alignment.TopCenter).padding(top = 8.dp),
                        roleTag = "PARTNER"
                    )
                }

                // Left Seat: Opponent
                leftOpp?.let { p ->
                    SeatBadge(
                        player = p,
                        cardCount = gs.game.handCounts[p.playerSeat.toString()] ?: 0,
                        isTurn = gs.game.currentTurnSeat == p.playerSeat,
                        modifier = Modifier.align(Alignment.CenterStart).padding(start = 6.dp),
                        roleTag = "OPP"
                    )
                }

                // Right Seat: Opponent
                rightOpp?.let { p ->
                    SeatBadge(
                        player = p,
                        cardCount = gs.game.handCounts[p.playerSeat.toString()] ?: 0,
                        isTurn = gs.game.currentTurnSeat == p.playerSeat,
                        modifier = Modifier.align(Alignment.CenterEnd).padding(end = 6.dp),
                        roleTag = "OPP"
                    )
                }

                // Center Trick Area
                Surface(
                    modifier = Modifier
                        .align(Alignment.Center)
                        .size(width = if (isLandscape) 250.dp else 210.dp, height = if (isLandscape) 150.dp else 170.dp),
                    shape = RoundedCornerShape(28.dp),
                    color = DarkGreen.copy(alpha = 0.45f),
                    border = BorderStroke(1.5.dp, Gold.copy(alpha = 0.35f))
                ) {
                    Box(modifier = Modifier.fillMaxSize()) {
                        val trick = heldTrick?.cards ?: gs.game.currentTrick
                        if (trick.isEmpty()) {
                            Column(modifier = Modifier.align(Alignment.Center), horizontalAlignment = Alignment.CenterHorizontally) {
                                Text(
                                    if (gs.game.phase == "TRUMP_SELECTION") "Select Trump Suit"
                                    else "Trick ${gs.game.tricksPlayed + 1}",
                                    color = Gold,
                                    fontWeight = FontWeight.Bold,
                                    fontSize = 14.sp
                                )
                                Text(
                                    if (isMyPlayTurn) "Your Lead!" else "Waiting...",
                                    color = TextMuted,
                                    fontSize = 11.sp
                                )
                            }
                        } else {
                            trick.forEach { pc ->
                                val offset = (pc.seat - mySeat + 4) % 4
                                val align = when (offset) {
                                    0 -> Alignment.BottomCenter
                                    1 -> Alignment.CenterStart
                                    2 -> Alignment.TopCenter
                                    else -> Alignment.CenterEnd
                                }
                                PlayingCardView(
                                    card = pc.card,
                                    width = 50.dp,
                                    height = 70.dp,
                                    isWinner = heldTrick?.winningSeat == pc.seat,
                                    isTrump = pc.card.suit == gs.game.trumpSuit,
                                    modifier = Modifier.align(align).padding(6.dp)
                                )
                            }
                        }
                    }
                }

                // Floating emoji / quick chat bubble
                ui.floatingMessage?.let { msg ->
                    Surface(
                        modifier = Modifier.align(Alignment.TopEnd).padding(12.dp),
                        shape = RoundedCornerShape(14.dp),
                        color = DarkGreen.copy(alpha = 0.92f),
                        border = BorderStroke(1.dp, Gold)
                    ) {
                        Text(
                            text = "${msg.senderName}: ${msg.text}",
                            color = OffWhite,
                            fontSize = if (msg.isEmoji) 20.sp else 12.sp,
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)
                        )
                    }
                }

                // Trump Selection Overlay
                if (isMyTrumpTurn) {
                    TrumpSelectionDialog(
                        availableSuits = gs.game.availableTrumpSuits,
                        onSelect = onSelectTrump,
                        modifier = Modifier.align(Alignment.Center)
                    )
                }
            }

            // Bottom Player Turn Bar + Quick Reactions & Chat
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    me?.let {
                        PlayerAvatar(it.displayName, it.team, it.isBot, it.isHost, isMyPlayTurn || isMyTrumpTurn, it.connectionStatus, size = 32.dp)
                    }
                    Text(
                        when {
                            isMyTrumpTurn -> "Choose Trump from your 5 cards!"
                            isMyPlayTurn -> if (ui.selectedCardCode != null) "Tap selected card again to play" else "YOUR TURN — Tap a highlighted card"
                            else -> "Waiting for Seat ${gs.game.currentTurnSeat + 1}..."
                        },
                        color = if (isMyPlayTurn || isMyTrumpTurn) Gold else TextMuted,
                        fontWeight = if (isMyPlayTurn || isMyTrumpTurn) FontWeight.Bold else FontWeight.Normal,
                        fontSize = 12.sp
                    )
                }
                Row {
                    IconButton(onClick = { showReactions = !showReactions; showQuickChat = false }, modifier = Modifier.size(34.dp)) {
                        Icon(Icons.Default.EmojiEmotions, contentDescription = "Emoji", tint = Gold, modifier = Modifier.size(20.dp))
                    }
                    IconButton(onClick = { showQuickChat = !showQuickChat; showReactions = false }, modifier = Modifier.size(34.dp)) {
                        Icon(Icons.Default.ChatBubbleOutline, contentDescription = "Quick Chat", tint = Gold, modifier = Modifier.size(20.dp))
                    }
                }
            }

            AnimatedVisibility(visible = showReactions) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp),
                    horizontalArrangement = Arrangement.SpaceEvenly
                ) {
                    listOf("🔥", "👏", "😂", "😱", "👑", "♠️").forEach { emoji ->
                        Text(
                            text = emoji,
                            fontSize = 24.sp,
                            modifier = Modifier.clickable {
                                onSendReaction(emoji)
                                showReactions = false
                            }.padding(6.dp)
                        )
                    }
                }
            }

            AnimatedVisibility(visible = showQuickChat) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState())
                        .padding(horizontal = 12.dp, vertical = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    listOf("Nice play!", "Good luck!", "Trump time!", "Partner got it!", "GG!").forEach { msg ->
                        AssistChip(
                            onClick = { onSendChat(msg); showQuickChat = false },
                            label = { Text(msg, color = OffWhite, fontSize = 12.sp) }
                        )
                    }
                }
            }

            // Player's Fanned Hand at Bottom
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(DarkGreen.copy(alpha = 0.72f))
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 14.dp, vertical = if (isLandscape) 8.dp else 14.dp),
                horizontalArrangement = Arrangement.spacedBy((-14).dp),
                verticalAlignment = Alignment.Bottom
            ) {
                gs.game.myHand.forEach { card ->
                    val legal = !isMyPlayTurn || gs.game.legalCardCodes.contains(card.code)
                    PlayingCardView(
                        card = card,
                        width = if (isLandscape) 56.dp else 64.dp,
                        height = if (isLandscape) 78.dp else 92.dp,
                        isLegal = legal,
                        isSelected = ui.selectedCardCode == card.code,
                        isTrump = card.suit == gs.game.trumpSuit,
                        onClick = if (isMyPlayTurn && legal) ({ onCardClick(card) }) else null
                    )
                }
            }
        }
    }
}

@Composable
private fun ScorePill(team: String, tricks: Int, rounds: Int, color: Color) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = color.copy(alpha = 0.2f),
        border = BorderStroke(1.dp, color)
    ) {
        Row(modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(team, color = color, fontWeight = FontWeight.ExtraBold, fontSize = 12.sp)
            Spacer(Modifier.width(5.dp))
            Text("$tricks", color = OffWhite, fontWeight = FontWeight.Bold, fontSize = 13.sp)
            Text(" (R:$rounds)", color = TextMuted, fontSize = 10.sp)
        }
    }
}

@Composable
private fun SeatBadge(
    player: GamePlayerRosterDto,
    cardCount: Int,
    isTurn: Boolean,
    modifier: Modifier = Modifier,
    roleTag: String
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        color = if (isTurn) FeltHighlight else DarkGreen.copy(alpha = 0.78f),
        border = BorderStroke(if (isTurn) 2.dp else 1.dp, if (isTurn) Gold else Gold.copy(alpha = 0.25f))
    ) {
        Row(modifier = Modifier.padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            PlayerAvatar(player.displayName, player.team, player.isBot || player.botSubstituted, player.isHost, isTurn, player.connectionStatus, size = 32.dp)
            Spacer(Modifier.width(6.dp))
            Column {
                Text(player.displayName.take(11), color = OffWhite, fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
                Text("$roleTag • ${player.team}", color = if (player.team == "A") TeamABlue else TeamBAmber, fontSize = 9.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.width(6.dp))
            CardBackMini(count = cardCount)
        }
    }
}

@Composable
private fun TrumpSelectionDialog(
    availableSuits: List<String>,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier.padding(20.dp),
        shape = RoundedCornerShape(22.dp),
        color = DarkGreen.copy(alpha = 0.96f),
        border = BorderStroke(2.dp, Gold),
        shadowElevation = 12.dp
    ) {
        Column(
            modifier = Modifier.padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("SELECT TRUMP SUIT", color = Gold, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, letterSpacing = 1.sp)
            Text("Only suits in your initial 5 cards are available.", color = TextMuted, fontSize = 11.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                listOf("SPADES", "HEARTS", "DIAMONDS", "CLUBS").forEach { suit ->
                    val enabled = availableSuits.contains(suit)
                    Surface(
                        modifier = Modifier
                            .size(58.dp)
                            .then(if (enabled) Modifier.clickable { onSelect(suit) } else Modifier),
                        shape = RoundedCornerShape(14.dp),
                        color = if (enabled) OffWhite else DarkGreen.copy(alpha = 0.4f),
                        border = BorderStroke(if (enabled) 2.dp else 1.dp, if (enabled) Gold else TextMuted.copy(alpha = 0.2f))
                    ) {
                        Box(contentAlignment = Alignment.Center) {
                            Text(
                                text = suitSymbol(suit),
                                color = if (enabled) suitColor(suit) else TextMuted.copy(alpha = 0.25f),
                                fontSize = 30.sp,
                                fontWeight = FontWeight.Bold
                            )
                        }
                    }
                }
            }
        }
    }
}
