package com.chiibhai.cardgame.navigation

object NavRoutes {
    const val SPLASH = "splash"
    const val LOGIN = "login"
    const val CHOOSE_NAME = "choose_name"
    const val HOME = "home"
    const val PROFILE = "profile"
    const val CREATE_ROOM = "create_room"
    const val JOIN_ROOM = "join_room"
    const val LOBBY = "lobby/{roomCode}"
    const val GAME_TABLE = "game/{roomCode}"
    const val ROUND_RESULT = "round_result"
    const val FINAL_RESULT = "final_result"
    const val PRACTICE = "practice"
    const val MATCH_HISTORY = "match_history"
    const val STATS = "stats"
    const val LEADERBOARD = "leaderboard"
    const val SETTINGS = "settings"

    fun lobby(code: String) = "lobby/$code"
    fun game(code: String) = "game/$code"
}
