package com.chiibhai.cardgame.data

import com.google.gson.annotations.SerializedName

// --- Auth ---
data class GoogleAuthRequest(@SerializedName("id_token") val idToken: String)
data class RefreshTokenRequest(@SerializedName("refresh_token") val refreshToken: String)
data class LogoutRequest(@SerializedName("refresh_token") val refreshToken: String?)

data class UserSummary(
    val id: Int,
    val email: String,
    @SerializedName("display_name") val displayName: String,
    @SerializedName("profile_picture") val profilePicture: String? = null,
    @SerializedName("needs_profile_setup") val needsProfileSetup: Boolean = false,
    @SerializedName("created_at") val createdAt: String = ""
)

data class UpdateProfileRequest(@SerializedName("display_name") val displayName: String)

data class AuthTokenResponse(
    @SerializedName("access_token") val accessToken: String,
    @SerializedName("refresh_token") val refreshToken: String,
    @SerializedName("token_type") val tokenType: String = "bearer",
    @SerializedName("expires_in") val expiresIn: Int = 1800,
    val user: UserSummary,
    @SerializedName("is_new_user") val isNewUser: Boolean = false
)

// --- Profile, Stats, History, Leaderboard ---
data class PlayerStatsDto(
    @SerializedName("user_id") val userId: Int,
    @SerializedName("games_played") val gamesPlayed: Int,
    @SerializedName("games_won") val gamesWon: Int,
    @SerializedName("rounds_won") val roundsWon: Int,
    @SerializedName("tricks_won") val tricksWon: Int,
    @SerializedName("win_percentage") val winPercentage: Double
)

data class PlayerProfileDto(
    val id: Int,
    @SerializedName("google_subject") val googleSubject: String,
    val email: String,
    @SerializedName("display_name") val displayName: String,
    @SerializedName("profile_picture") val profilePicture: String? = null,
    @SerializedName("needs_profile_setup") val needsProfileSetup: Boolean = false,
    @SerializedName("created_at") val createdAt: String = "",
    val stats: PlayerStatsDto
)

data class MatchHistoryItemDto(
    @SerializedName("session_id") val sessionId: Int,
    @SerializedName("room_code") val roomCode: String,
    val status: String,
    @SerializedName("played_at") val playedAt: String,
    @SerializedName("ended_at") val endedAt: String? = null,
    @SerializedName("rounds_played") val roundsPlayed: Int,
    @SerializedName("team_a_rounds_won") val teamARoundsWon: Int,
    @SerializedName("team_b_rounds_won") val teamBRoundsWon: Int,
    @SerializedName("team_a_total_tricks") val teamATotalTricks: Int,
    @SerializedName("team_b_total_tricks") val teamBTotalTricks: Int,
    @SerializedName("my_team") val myTeam: String? = null,
    val won: Boolean? = null
)

data class MatchHistoryResponse(val items: List<MatchHistoryItemDto>)

data class LeaderboardEntryDto(
    val rank: Int,
    @SerializedName("user_id") val userId: Int,
    @SerializedName("display_name") val displayName: String,
    @SerializedName("profile_picture") val profilePicture: String? = null,
    @SerializedName("games_played") val gamesPlayed: Int,
    @SerializedName("games_won") val gamesWon: Int,
    @SerializedName("rounds_won") val roundsWon: Int,
    @SerializedName("tricks_won") val tricksWon: Int,
    @SerializedName("win_percentage") val winPercentage: Double
)

data class LeaderboardResponse(val entries: List<LeaderboardEntryDto>)

// --- Rooms & Teams ---
data class CreateRoomRequest(@SerializedName("bot_difficulty") val botDifficulty: String = "MEDIUM")
data class ReadyRequest(val ready: Boolean = true)
data class ChangeTeamRequest(
    val team: String,
    @SerializedName("preferred_seat") val preferredSeat: Int? = null,
    @SerializedName("target_player_id") val targetPlayerId: Int? = null
)
data class AddBotRequest(
    val team: String? = null,
    val seat: Int? = null,
    val difficulty: String = "MEDIUM"
)

data class RoomPlayerDto(
    val id: Int,
    @SerializedName("user_id") val userId: Int? = null,
    @SerializedName("display_name") val displayName: String,
    @SerializedName("profile_picture") val profilePicture: String? = null,
    @SerializedName("player_seat") val playerSeat: Int,
    val team: String,
    @SerializedName("ready_status") val readyStatus: Boolean = false,
    @SerializedName("is_bot") val isBot: Boolean = false,
    @SerializedName("bot_difficulty") val botDifficulty: String? = null,
    @SerializedName("bot_substituted") val botSubstituted: Boolean = false,
    @SerializedName("connection_status") val connectionStatus: String = "ONLINE",
    @SerializedName("is_host") val isHost: Boolean = false
)

data class RoomDto(
    val id: Int,
    @SerializedName("room_code") val roomCode: String,
    @SerializedName("host_user_id") val hostUserId: Int,
    @SerializedName("host_name") val hostName: String,
    val status: String,
    @SerializedName("teams_locked") val teamsLocked: Boolean,
    @SerializedName("is_practice") val isPractice: Boolean,
    @SerializedName("bot_difficulty") val botDifficulty: String,
    @SerializedName("created_at") val createdAt: String,
    @SerializedName("player_count") val playerCount: Int,
    @SerializedName("available_slots") val availableSlots: Int,
    val players: List<RoomPlayerDto>,
    @SerializedName("team_a") val teamA: List<RoomPlayerDto>,
    @SerializedName("team_b") val teamB: List<RoomPlayerDto>,
    @SerializedName("active_session_id") val activeSessionId: Int? = null
)

// --- Game Engine State & Actions ---
data class CardDto(
    val code: String,
    val rank: String,
    val suit: String,
    val symbol: String,
    val strength: Int
) {
    val isRed: Boolean get() = suit == "HEARTS" || suit == "DIAMONDS"
}

data class PlayedCardDto(
    val seat: Int,
    val team: String,
    val card: CardDto
)

data class CompletedTrickDto(
    @SerializedName("trick_number") val trickNumber: Int,
    @SerializedName("lead_seat") val leadSeat: Int,
    @SerializedName("lead_suit") val leadSuit: String,
    val cards: List<PlayedCardDto>,
    @SerializedName("winning_seat") val winningSeat: Int,
    @SerializedName("winning_team") val winningTeam: String
)

data class GameEngineViewDto(
    @SerializedName("round_number") val roundNumber: Int,
    val phase: String,
    @SerializedName("dealer_seat") val dealerSeat: Int,
    @SerializedName("trump_selector_seat") val trumpSelectorSeat: Int,
    @SerializedName("trump_suit") val trumpSuit: String? = null,
    @SerializedName("available_trump_suits") val availableTrumpSuits: List<String> = emptyList(),
    @SerializedName("current_turn_seat") val currentTurnSeat: Int,
    @SerializedName("lead_seat") val leadSeat: Int? = null,
    @SerializedName("lead_suit") val leadSuit: String? = null,
    @SerializedName("current_trick") val currentTrick: List<PlayedCardDto> = emptyList(),
    @SerializedName("last_completed_trick") val lastCompletedTrick: CompletedTrickDto? = null,
    @SerializedName("tricks_played") val tricksPlayed: Int = 0,
    @SerializedName("tricks_remaining") val tricksRemaining: Int = 13,
    @SerializedName("team_a_tricks") val teamATricks: Int = 0,
    @SerializedName("team_b_tricks") val teamBTricks: Int = 0,
    @SerializedName("winning_team") val winningTeam: String? = null,
    @SerializedName("move_sequence") val moveSequence: Int = 0,
    @SerializedName("hand_counts") val handCounts: Map<String, Int> = emptyMap(),
    @SerializedName("my_seat") val mySeat: Int? = null,
    @SerializedName("my_hand") val myHand: List<CardDto> = emptyList(),
    @SerializedName("legal_card_codes") val legalCardCodes: List<String> = emptyList()
)

data class RoundHistoryItemDto(
    @SerializedName("round_number") val roundNumber: Int,
    @SerializedName("dealer_seat") val dealerSeat: Int,
    @SerializedName("trump_suit") val trumpSuit: String? = null,
    @SerializedName("team_a_tricks") val teamATricks: Int,
    @SerializedName("team_b_tricks") val teamBTricks: Int,
    @SerializedName("winning_team") val winningTeam: String? = null,
    val status: String
)

data class VotingSummaryDto(
    @SerializedName("round_number") val roundNumber: Int,
    @SerializedName("continue_count") val continueCount: Int = 0,
    @SerializedName("end_count") val endCount: Int = 0,
    @SerializedName("eligible_voters") val eligibleVoters: Int = 0,
    val resolved: Boolean = false,
    val outcome: String? = null
)

data class GamePlayerRosterDto(
    @SerializedName("player_id") val playerId: Int,
    @SerializedName("user_id") val userId: Int? = null,
    @SerializedName("display_name") val displayName: String,
    @SerializedName("profile_picture") val profilePicture: String? = null,
    @SerializedName("player_seat") val playerSeat: Int,
    val team: String,
    @SerializedName("is_bot") val isBot: Boolean = false,
    @SerializedName("bot_difficulty") val botDifficulty: String? = null,
    @SerializedName("bot_substituted") val botSubstituted: Boolean = false,
    @SerializedName("connection_status") val connectionStatus: String = "ONLINE",
    @SerializedName("is_host") val isHost: Boolean = false
)

data class GameStateViewDto(
    @SerializedName("room_code") val roomCode: String,
    @SerializedName("room_status") val roomStatus: String,
    @SerializedName("teams_locked") val teamsLocked: Boolean,
    @SerializedName("is_practice") val isPractice: Boolean,
    @SerializedName("session_id") val sessionId: Int,
    @SerializedName("session_status") val sessionStatus: String,
    @SerializedName("team_a_rounds_won") val teamARoundsWon: Int,
    @SerializedName("team_b_rounds_won") val teamBRoundsWon: Int,
    @SerializedName("team_a_total_tricks") val teamATotalTricks: Int,
    @SerializedName("team_b_total_tricks") val teamBTotalTricks: Int,
    @SerializedName("rounds_history") val roundsHistory: List<RoundHistoryItemDto> = emptyList(),
    val players: List<GamePlayerRosterDto> = emptyList(),
    val voting: VotingSummaryDto? = null,
    val game: GameEngineViewDto
)

data class SelectTrumpRequest(val suit: String)
data class PlayCardRequest(
    @SerializedName("card_code") val cardCode: String,
    @SerializedName("expected_move_sequence") val expectedMoveSequence: Int? = null
)
data class RoundVoteRequest(val decision: String)
data class ReactionRequest(val emoji: String)
data class QuickChatRequest(val message: String)

data class GameActionResponse(
    val status: String,
    @SerializedName("game_state") val gameState: GameStateViewDto
)

data class VoteResponse(
    val status: String,
    val voting: VotingSummaryDto,
    @SerializedName("game_state") val gameState: GameStateViewDto,
    val summary: FinalSessionSummaryDto? = null
)

data class FinalSessionSummaryDto(
    @SerializedName("session_id") val sessionId: Int,
    @SerializedName("room_code") val roomCode: String,
    val status: String,
    @SerializedName("winning_team") val winningTeam: String? = null,
    @SerializedName("rounds_played") val roundsPlayed: Int,
    @SerializedName("team_a_rounds_won") val teamARoundsWon: Int,
    @SerializedName("team_b_rounds_won") val teamBRoundsWon: Int,
    @SerializedName("team_a_total_tricks") val teamATotalTricks: Int,
    @SerializedName("team_b_total_tricks") val teamBTotalTricks: Int,
    @SerializedName("teams_unlocked") val teamsUnlocked: Boolean,
    val players: List<GamePlayerRosterDto> = emptyList()
)

data class EndSessionResponse(
    val status: String,
    val summary: FinalSessionSummaryDto
)

data class FloatingTableMessage(
    val senderName: String,
    val text: String,
    val isEmoji: Boolean
)
