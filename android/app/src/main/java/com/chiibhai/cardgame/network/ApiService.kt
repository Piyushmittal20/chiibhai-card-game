package com.chiibhai.cardgame.network

import com.chiibhai.cardgame.data.*
import retrofit2.http.*

interface ApiService {
    // Authentication
    @POST("api/v1/auth/google")
    suspend fun googleLogin(@Body body: GoogleAuthRequest): AuthTokenResponse

    @POST("api/v1/auth/refresh")
    suspend fun refreshToken(@Body body: RefreshTokenRequest): AuthTokenResponse

    @POST("api/v1/auth/logout")
    suspend fun logout(@Body body: LogoutRequest): Map<String, Any>

    @GET("api/v1/auth/me")
    suspend fun getMe(): UserSummary

    // Player Data
    @GET("api/v1/users/me")
    suspend fun getProfile(): PlayerProfileDto

    @PUT("api/v1/users/me/profile")
    suspend fun updateProfile(@Body body: UpdateProfileRequest): PlayerProfileDto

    @GET("api/v1/users/me/stats")
    suspend fun getStats(): PlayerStatsDto

    @GET("api/v1/users/me/history")
    suspend fun getHistory(@Query("limit") limit: Int = 25): MatchHistoryResponse

    @GET("api/v1/leaderboard")
    suspend fun getLeaderboard(@Query("limit") limit: Int = 50): LeaderboardResponse

    // Rooms
    @POST("api/v1/rooms")
    suspend fun createRoom(@Body body: CreateRoomRequest): RoomDto

    @POST("api/v1/rooms/practice")
    suspend fun createPracticeRoom(@Body body: CreateRoomRequest): RoomDto

    @GET("api/v1/rooms/{roomCode}")
    suspend fun getRoom(@Path("roomCode") roomCode: String): RoomDto

    @POST("api/v1/rooms/{roomCode}/join")
    suspend fun joinRoom(@Path("roomCode") roomCode: String): RoomDto

    @POST("api/v1/rooms/{roomCode}/leave")
    suspend fun leaveRoom(@Path("roomCode") roomCode: String): RoomDto

    @POST("api/v1/rooms/{roomCode}/ready")
    suspend fun setReady(@Path("roomCode") roomCode: String, @Body body: ReadyRequest): RoomDto

    // Teams & Bots
    @PUT("api/v1/rooms/{roomCode}/team")
    suspend fun changeTeam(@Path("roomCode") roomCode: String, @Body body: ChangeTeamRequest): RoomDto

    @POST("api/v1/rooms/{roomCode}/add-bot")
    suspend fun addBot(@Path("roomCode") roomCode: String, @Body body: AddBotRequest): RoomDto

    // Games
    @POST("api/v1/rooms/{roomCode}/start")
    suspend fun startGame(@Path("roomCode") roomCode: String): GameActionResponse

    @GET("api/v1/rooms/{roomCode}/game")
    suspend fun getGame(@Path("roomCode") roomCode: String): GameStateViewDto

    @POST("api/v1/rooms/{roomCode}/trump")
    suspend fun selectTrump(@Path("roomCode") roomCode: String, @Body body: SelectTrumpRequest): GameActionResponse

    @POST("api/v1/rooms/{roomCode}/play-card")
    suspend fun playCard(@Path("roomCode") roomCode: String, @Body body: PlayCardRequest): GameActionResponse

    @POST("api/v1/rooms/{roomCode}/round-vote")
    suspend fun roundVote(@Path("roomCode") roomCode: String, @Body body: RoundVoteRequest): VoteResponse

    @POST("api/v1/rooms/{roomCode}/end-session")
    suspend fun endSession(@Path("roomCode") roomCode: String): EndSessionResponse

    @POST("api/v1/rooms/{roomCode}/reaction")
    suspend fun sendReaction(@Path("roomCode") roomCode: String, @Body body: ReactionRequest): Map<String, Any>

    @POST("api/v1/rooms/{roomCode}/chat")
    suspend fun sendQuickChat(@Path("roomCode") roomCode: String, @Body body: QuickChatRequest): Map<String, Any>
}
