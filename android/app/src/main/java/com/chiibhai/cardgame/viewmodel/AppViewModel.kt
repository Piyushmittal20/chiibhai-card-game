package com.chiibhai.cardgame.viewmodel

import android.app.Application
import android.content.Context
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.chiibhai.cardgame.ChiiBhaiApplication
import com.chiibhai.cardgame.auth.GoogleAuthManager
import com.chiibhai.cardgame.auth.GoogleSignInResult
import com.chiibhai.cardgame.data.*
import com.chiibhai.cardgame.network.ChiiBhaiWebSocketClient
import com.chiibhai.cardgame.network.NetworkModule
import com.chiibhai.cardgame.utils.FeedbackUtils
import com.google.gson.Gson
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class AppUiState(
    val isCheckingSession: Boolean = true,
    val isLoading: Boolean = false,
    val user: UserSummary? = null,
    val profile: PlayerProfileDto? = null,
    val stats: PlayerStatsDto? = null,
    val history: List<MatchHistoryItemDto> = emptyList(),
    val leaderboard: List<LeaderboardEntryDto> = emptyList(),
    val currentRoom: RoomDto? = null,
    val gameState: GameStateViewDto? = null,
    val finalSummary: FinalSessionSummaryDto? = null,
    val floatingMessage: FloatingTableMessage? = null,
    val errorMessage: String? = null,
    val infoMessage: String? = null,
    val selectedCardCode: String? = null,
    val wsConnected: Boolean = false,
    val soundEnabled: Boolean = true,
    val hapticsEnabled: Boolean = true,
    val serverBaseUrl: String = ""
)

class AppViewModel(application: Application) : AndroidViewModel(application) {
    private val prefs = (application as ChiiBhaiApplication).preferencesManager
    private val googleAuth = GoogleAuthManager(application)
    private val wsClient = ChiiBhaiWebSocketClient()
    private val gson = Gson()

    private val _ui = MutableStateFlow(AppUiState())
    val ui: StateFlow<AppUiState> = _ui.asStateFlow()

    init {
        viewModelScope.launch {
            prefs.soundEnabledFlow.collect { enabled -> _ui.update { it.copy(soundEnabled = enabled) } }
        }
        viewModelScope.launch {
            prefs.hapticsEnabledFlow.collect { enabled -> _ui.update { it.copy(hapticsEnabled = enabled) } }
        }
        viewModelScope.launch {
            prefs.baseUrlFlow.collect { url -> _ui.update { it.copy(serverBaseUrl = url) } }
        }
        viewModelScope.launch {
            wsClient.connected.collect { ok -> _ui.update { it.copy(wsConnected = ok) } }
        }
        viewModelScope.launch {
            wsClient.events.collect { json -> handleWebSocketEvent(json) }
        }
        restoreSession()
    }

    private suspend fun api() = NetworkModule.getApi(prefs.getBaseUrl())

    fun clearError() = _ui.update { it.copy(errorMessage = null) }
    fun clearInfo() = _ui.update { it.copy(infoMessage = null) }

    fun restoreSession() {
        viewModelScope.launch {
            _ui.update { it.copy(isCheckingSession = true) }
            val token = prefs.getAccessToken()
            val cached = prefs.cachedUserFlow.first()
            if (token.isNullOrBlank()) {
                _ui.update { it.copy(isCheckingSession = false, user = null) }
                return@launch
            }
            _ui.update { it.copy(user = cached) }
            try {
                val me = api().getMe()
                _ui.update { it.copy(user = me, isCheckingSession = false) }
                loadProfile()
            } catch (_: Exception) {
                // Keep cached user only if refresh still works; otherwise prompt sign-in
                val stillHasToken = !prefs.getAccessToken().isNullOrBlank()
                _ui.update {
                    it.copy(
                        isCheckingSession = false,
                        user = if (stillHasToken) cached else null
                    )
                }
            }
        }
    }

    fun signInWithGoogle(activityContext: Context, onSuccess: (Boolean) -> Unit) {
        viewModelScope.launch {
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            when (val res = googleAuth.signIn(activityContext)) {
                is GoogleSignInResult.Error -> {
                    _ui.update { it.copy(isLoading = false, errorMessage = res.message) }
                }
                is GoogleSignInResult.Success -> {
                    try {
                        val tokens = api().googleLogin(GoogleAuthRequest(res.idToken))
                        prefs.saveSession(tokens)
                        _ui.update { it.copy(isLoading = false, user = tokens.user) }
                        loadProfile()
                        onSuccess(tokens.user.needsProfileSetup || tokens.user.displayName.isBlank())
                    } catch (e: Exception) {
                        _ui.update {
                            it.copy(
                                isLoading = false,
                                errorMessage = "Backend authentication failed: ${e.message}"
                            )
                        }
                    }
                }
            }
        }
    }

    fun updateDisplayName(newName: String, onSaved: () -> Unit = {}) {
        val cleaned = newName.trim().replace(Regex("\\s+"), " ")
        if (cleaned.length < 2 || cleaned.length > 30) {
            _ui.update { it.copy(errorMessage = "Please choose a name between 2 and 30 characters.") }
            return
        }
        viewModelScope.launch {
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            try {
                val prof = api().updateProfile(UpdateProfileRequest(cleaned))
                val updatedUser = _ui.value.user?.copy(
                    displayName = prof.displayName,
                    profilePicture = null,
                    needsProfileSetup = false
                )
                _ui.update {
                    it.copy(
                        isLoading = false,
                        user = updatedUser,
                        profile = prof,
                        stats = prof.stats,
                        infoMessage = "Display name saved!"
                    )
                }
                onSaved()
            } catch (e: Exception) {
                _ui.update { it.copy(isLoading = false, errorMessage = e.message) }
            }
        }
    }

    fun logout(onLoggedOut: () -> Unit) {
        viewModelScope.launch {
            wsClient.disconnect()
            try {
                val refresh = prefs.getRefreshToken()
                api().logout(LogoutRequest(refresh))
            } catch (_: Exception) {
                // Clear local credentials even if server is unreachable
            }
            googleAuth.signOut()
            prefs.clearSession()
            _ui.update {
                AppUiState(
                    isCheckingSession = false,
                    soundEnabled = it.soundEnabled,
                    hapticsEnabled = it.hapticsEnabled,
                    serverBaseUrl = it.serverBaseUrl
                )
            }
            onLoggedOut()
        }
    }

    fun loadProfile() {
        viewModelScope.launch {
            try {
                val prof = api().getProfile()
                _ui.update { it.copy(profile = prof, stats = prof.stats) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun loadHistory() {
        viewModelScope.launch {
            try {
                val res = api().getHistory()
                _ui.update { it.copy(history = res.items) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun loadLeaderboard() {
        viewModelScope.launch {
            try {
                val res = api().getLeaderboard()
                _ui.update { it.copy(leaderboard = res.entries) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun createRoom(difficulty: String, onCreated: (RoomDto) -> Unit) {
        viewModelScope.launch {
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            try {
                val room = api().createRoom(CreateRoomRequest(difficulty))
                _ui.update { it.copy(isLoading = false, currentRoom = room) }
                connectRoomSocket(room.roomCode)
                onCreated(room)
            } catch (e: Exception) {
                _ui.update { it.copy(isLoading = false, errorMessage = "Could not create room: ${e.message}") }
            }
        }
    }

    fun createPracticeRoom(difficulty: String, onStarted: (String) -> Unit) {
        viewModelScope.launch {
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            try {
                val room = api().createPracticeRoom(CreateRoomRequest(difficulty))
                val started = api().startGame(room.roomCode)
                _ui.update { it.copy(isLoading = false, currentRoom = room, gameState = started.gameState) }
                connectRoomSocket(room.roomCode)
                onStarted(room.roomCode)
            } catch (e: Exception) {
                _ui.update { it.copy(isLoading = false, errorMessage = "Could not start practice: ${e.message}") }
            }
        }
    }

    fun joinRoom(roomCode: String, onJoined: (RoomDto) -> Unit) {
        viewModelScope.launch {
            val code = roomCode.trim().uppercase()
            if (code.length < 4) {
                _ui.update { it.copy(errorMessage = "Please enter a valid room code.") }
                return@launch
            }
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            try {
                val room = api().joinRoom(code)
                _ui.update { it.copy(isLoading = false, currentRoom = room) }
                connectRoomSocket(room.roomCode)
                onJoined(room)
            } catch (e: Exception) {
                _ui.update { it.copy(isLoading = false, errorMessage = "Could not join room: ${e.message}") }
            }
        }
    }

    fun refreshRoom(roomCode: String) {
        viewModelScope.launch {
            try {
                val room = api().getRoom(roomCode)
                _ui.update { it.copy(currentRoom = room) }
            } catch (_: Exception) {
            }
        }
    }

    fun leaveRoom(onLeft: () -> Unit) {
        val code = _ui.value.currentRoom?.roomCode ?: return onLeft()
        viewModelScope.launch {
            try {
                api().leaveRoom(code)
            } catch (_: Exception) {
            }
            wsClient.disconnect()
            _ui.update { it.copy(currentRoom = null, gameState = null, selectedCardCode = null) }
            onLeft()
        }
    }

    fun switchTeam(team: String, preferredSeat: Int? = null, targetPlayerId: Int? = null) {
        val code = _ui.value.currentRoom?.roomCode ?: return
        viewModelScope.launch {
            try {
                val room = api().changeTeam(code, ChangeTeamRequest(team, preferredSeat, targetPlayerId))
                _ui.update { it.copy(currentRoom = room) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = "Team switch failed: ${e.message}") }
            }
        }
    }

    fun toggleReady(ready: Boolean) {
        val code = _ui.value.currentRoom?.roomCode ?: return
        viewModelScope.launch {
            try {
                val room = api().setReady(code, ReadyRequest(ready))
                _ui.update { it.copy(currentRoom = room) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun addBot(team: String, difficulty: String = "MEDIUM") {
        val code = _ui.value.currentRoom?.roomCode ?: return
        viewModelScope.launch {
            try {
                val room = api().addBot(code, AddBotRequest(team = team, difficulty = difficulty))
                _ui.update { it.copy(currentRoom = room) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = "Could not add bot: ${e.message}") }
            }
        }
    }

    fun startGame(onStarted: (String) -> Unit) {
        val code = _ui.value.currentRoom?.roomCode ?: return
        viewModelScope.launch {
            _ui.update { it.copy(isLoading = true, errorMessage = null) }
            try {
                val res = api().startGame(code)
                _ui.update { it.copy(isLoading = false, gameState = res.gameState, finalSummary = null) }
                onStarted(code)
            } catch (e: Exception) {
                _ui.update { it.copy(isLoading = false, errorMessage = "Cannot start game: ${e.message}") }
            }
        }
    }

    fun refreshGameState(roomCode: String? = null) {
        val code = roomCode ?: _ui.value.currentRoom?.roomCode ?: _ui.value.gameState?.roomCode ?: return
        viewModelScope.launch {
            try {
                val state = api().getGame(code)
                _ui.update { it.copy(gameState = state) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun selectTrump(suit: String) {
        val code = _ui.value.gameState?.roomCode ?: return
        viewModelScope.launch {
            try {
                val res = api().selectTrump(code, SelectTrumpRequest(suit))
                FeedbackUtils.playTrickWon(getApplication(), _ui.value.soundEnabled, _ui.value.hapticsEnabled)
                _ui.update { it.copy(gameState = res.gameState) }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun onCardTapped(card: CardDto) {
        val gs = _ui.value.gameState ?: return
        if (!gs.game.legalCardCodes.contains(card.code)) return
        if (_ui.value.selectedCardCode == card.code) {
            playCard(card.code)
        } else {
            FeedbackUtils.playCardClick(getApplication(), _ui.value.soundEnabled, _ui.value.hapticsEnabled)
            _ui.update { it.copy(selectedCardCode = card.code) }
        }
    }

    fun playCard(cardCode: String) {
        val gs = _ui.value.gameState ?: return
        viewModelScope.launch {
            _ui.update { it.copy(selectedCardCode = null) }
            try {
                val res = api().playCard(
                    gs.roomCode,
                    PlayCardRequest(cardCode, expectedMoveSequence = gs.game.moveSequence)
                )
                FeedbackUtils.playCardClick(getApplication(), _ui.value.soundEnabled, _ui.value.hapticsEnabled)
                _ui.update { it.copy(gameState = res.gameState) }
                if (res.gameState.game.phase == "ROUND_COMPLETE") {
                    FeedbackUtils.playRoundWon(getApplication(), _ui.value.soundEnabled, _ui.value.hapticsEnabled)
                }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = "Move rejected: ${e.message}") }
                refreshGameState(gs.roomCode)
            }
        }
    }

    fun castVote(decision: String, onResolvedContinue: () -> Unit = {}, onEnded: () -> Unit = {}) {
        val code = _ui.value.gameState?.roomCode ?: return
        viewModelScope.launch {
            try {
                val res = api().roundVote(code, RoundVoteRequest(decision))
                _ui.update {
                    it.copy(
                        gameState = res.gameState,
                        finalSummary = res.summary ?: it.finalSummary,
                        infoMessage = if (!res.voting.resolved) "Vote recorded ($decision). Waiting for other players..." else null
                    )
                }
                when (res.voting.outcome) {
                    "END" -> {
                        loadProfile()
                        refreshRoom(code)
                        onEnded()
                    }
                    "CONTINUE" -> {
                        onResolvedContinue()
                    }
                }
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun endSessionByHost(onEnded: () -> Unit) {
        val code = _ui.value.gameState?.roomCode ?: return
        viewModelScope.launch {
            try {
                val res = api().endSession(code)
                _ui.update { it.copy(finalSummary = res.summary) }
                loadProfile()
                refreshRoom(code)
                onEnded()
            } catch (e: Exception) {
                _ui.update { it.copy(errorMessage = e.message) }
            }
        }
    }

    fun sendReaction(emoji: String) {
        if (_ui.value.wsConnected) {
            wsClient.sendReaction(emoji)
        } else {
            val code = _ui.value.gameState?.roomCode ?: return
            viewModelScope.launch {
                try { api().sendReaction(code, ReactionRequest(emoji)) } catch (_: Exception) {}
            }
        }
    }

    fun sendQuickChat(message: String) {
        if (_ui.value.wsConnected) {
            wsClient.sendChat(message)
        } else {
            val code = _ui.value.gameState?.roomCode ?: return
            viewModelScope.launch {
                try { api().sendQuickChat(code, QuickChatRequest(message)) } catch (_: Exception) {}
            }
        }
    }

    fun setSoundEnabled(enabled: Boolean) { viewModelScope.launch { prefs.setSoundEnabled(enabled) } }
    fun setHapticsEnabled(enabled: Boolean) { viewModelScope.launch { prefs.setHapticsEnabled(enabled) } }
    fun updateServerBaseUrl(url: String) {
        val trimmed = url.trim()
        if (!trimmed.startsWith("http://") && !trimmed.startsWith("https://")) {
            _ui.update { it.copy(errorMessage = "Server URL must start with http:// or https://") }
            return
        }
        val normalized = if (trimmed.endsWith("/")) trimmed else "$trimmed/"
        viewModelScope.launch {
            prefs.setBaseUrl(normalized)
            _ui.update { it.copy(infoMessage = "Server URL updated to $normalized", errorMessage = null) }
        }
    }

    private fun connectRoomSocket(roomCode: String) {
        viewModelScope.launch {
            val token = prefs.getAccessToken() ?: return@launch
            val wsUrl = NetworkModule.buildWebSocketUrl(prefs.getBaseUrl(), roomCode, token)
            wsClient.connect(wsUrl)
        }
    }

    private fun handleWebSocketEvent(json: org.json.JSONObject) {
        val evt = json.optString("event")
        val data = json.optJSONObject("data")
        val code = json.optString("room_code").ifBlank { _ui.value.currentRoom?.roomCode }
        when (evt) {
            "player_joined", "player_left", "team_changed", "player_ready", "bot_added" -> {
                if (!code.isNullOrBlank()) refreshRoom(code)
            }
            "game_state_sync" -> {
                if (data != null) {
                    try {
                        val parsed = gson.fromJson(data.toString(), GameStateViewDto::class.java)
                        _ui.update { it.copy(gameState = parsed) }
                    } catch (_: Exception) {
                        if (!code.isNullOrBlank()) refreshGameState(code)
                    }
                }
            }
            "game_started" -> {
                if (!code.isNullOrBlank()) {
                    refreshRoom(code)
                    refreshGameState(code)
                }
            }
            "voting_updated", "round_completed" -> {
                if (!code.isNullOrBlank()) refreshGameState(code)
            }
            "session_completed" -> {
                if (data != null && data.has("rounds_played")) {
                    try {
                        val summary = gson.fromJson(data.toString(), FinalSessionSummaryDto::class.java)
                        _ui.update { it.copy(finalSummary = summary) }
                    } catch (_: Exception) {
                    }
                }
                if (!code.isNullOrBlank()) {
                    refreshRoom(code)
                    refreshGameState(code)
                }
                loadProfile()
            }
            "quick_reaction" -> {
                if (data != null) {
                    showFloating(data.optString("display_name"), data.optString("emoji"), true)
                }
            }
            "quick_chat" -> {
                if (data != null) {
                    showFloating(data.optString("display_name"), data.optString("message"), false)
                }
            }
            "bot_activated" -> {
                _ui.update { it.copy(infoMessage = "AI Bot took over a disconnected player's seat.") }
                if (!code.isNullOrBlank()) refreshGameState(code)
            }
        }
    }

    private fun showFloating(sender: String, text: String, isEmoji: Boolean) {
        viewModelScope.launch {
            _ui.update { it.copy(floatingMessage = FloatingTableMessage(sender, text, isEmoji)) }
            delay(2600)
            _ui.update { it.copy(floatingMessage = null) }
        }
    }

    override fun onCleared() {
        wsClient.disconnect()
        super.onCleared()
    }
}
