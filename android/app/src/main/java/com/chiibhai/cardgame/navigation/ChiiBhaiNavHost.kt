package com.chiibhai.cardgame.navigation

import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.chiibhai.cardgame.ui.screens.*
import com.chiibhai.cardgame.viewmodel.AppViewModel

@Composable
fun ChiiBhaiNavHost(vm: AppViewModel = viewModel()) {
    val navController = rememberNavController()
    val ui by vm.ui.collectAsState()

    NavHost(navController = navController, startDestination = NavRoutes.SPLASH) {
        composable(NavRoutes.SPLASH) {
            SplashScreen(
                isCheckingSession = ui.isCheckingSession,
                isLoggedIn = ui.user != null,
                onNavigateHome = {
                    val dest = if (ui.user?.needsProfileSetup == true || ui.user?.displayName.isNullOrBlank()) {
                        NavRoutes.CHOOSE_NAME
                    } else {
                        NavRoutes.HOME
                    }
                    navController.navigate(dest) {
                        popUpTo(NavRoutes.SPLASH) { inclusive = true }
                    }
                },
                onNavigateLogin = {
                    navController.navigate(NavRoutes.LOGIN) {
                        popUpTo(NavRoutes.SPLASH) { inclusive = true }
                    }
                }
            )
        }

        composable(NavRoutes.LOGIN) {
            GoogleLoginScreen(
                ui = ui,
                onDismissError = vm::clearError,
                onGoogleSignIn = { ctx ->
                    vm.signInWithGoogle(ctx) { needsSetup ->
                        val dest = if (needsSetup) NavRoutes.CHOOSE_NAME else NavRoutes.HOME
                        navController.navigate(dest) {
                            popUpTo(NavRoutes.LOGIN) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(NavRoutes.CHOOSE_NAME) {
            ChooseNameScreen(
                ui = ui,
                onDismissError = vm::clearError,
                onSaveName = { chosen ->
                    vm.updateDisplayName(chosen) {
                        navController.navigate(NavRoutes.HOME) {
                            popUpTo(NavRoutes.CHOOSE_NAME) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(NavRoutes.HOME) {
            HomeScreen(
                ui = ui,
                onCreateRoom = { navController.navigate(NavRoutes.CREATE_ROOM) },
                onJoinRoom = { navController.navigate(NavRoutes.JOIN_ROOM) },
                onPractice = { navController.navigate(NavRoutes.PRACTICE) },
                onProfile = { navController.navigate(NavRoutes.PROFILE) },
                onStats = {
                    vm.loadProfile()
                    navController.navigate(NavRoutes.STATS)
                },
                onHistory = {
                    vm.loadHistory()
                    navController.navigate(NavRoutes.MATCH_HISTORY)
                },
                onLeaderboard = {
                    vm.loadLeaderboard()
                    navController.navigate(NavRoutes.LEADERBOARD)
                },
                onSettings = { navController.navigate(NavRoutes.SETTINGS) }
            )
        }

        composable(NavRoutes.PROFILE) {
            ProfileScreen(
                ui = ui,
                onBack = { navController.popBackStack() },
                onLogout = {
                    vm.logout {
                        navController.navigate(NavRoutes.LOGIN) {
                            popUpTo(0) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(NavRoutes.CREATE_ROOM) {
            CreateRoomScreen(
                ui = ui,
                onBack = { navController.popBackStack() },
                onDismissError = vm::clearError,
                onCreate = { diff ->
                    vm.createRoom(diff) { room ->
                        navController.navigate(NavRoutes.lobby(room.roomCode)) {
                            popUpTo(NavRoutes.CREATE_ROOM) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(NavRoutes.JOIN_ROOM) {
            JoinRoomScreen(
                ui = ui,
                onBack = { navController.popBackStack() },
                onDismissError = vm::clearError,
                onJoin = { code ->
                    vm.joinRoom(code) { room ->
                        navController.navigate(NavRoutes.lobby(room.roomCode)) {
                            popUpTo(NavRoutes.JOIN_ROOM) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(
            route = NavRoutes.LOBBY,
            arguments = listOf(navArgument("roomCode") { type = NavType.StringType })
        ) { backStack ->
            val code = backStack.arguments?.getString("roomCode") ?: ""
            LobbyScreen(
                roomCode = code,
                ui = ui,
                onRefresh = { vm.refreshRoom(code) },
                onSwitchTeam = { team, seat, targetId -> vm.switchTeam(team, seat, targetId) },
                onAddBot = { team, diff -> vm.addBot(team, diff) },
                onToggleReady = vm::toggleReady,
                onStartGame = {
                    vm.startGame { startedCode ->
                        navController.navigate(NavRoutes.game(startedCode)) {
                            launchSingleTop = true
                        }
                    }
                },
                onGameStarted = { startedCode ->
                    navController.navigate(NavRoutes.game(startedCode)) {
                        launchSingleTop = true
                    }
                },
                onLeave = {
                    vm.leaveRoom { navController.popBackStack(NavRoutes.HOME, false) }
                },
                onDismissError = vm::clearError
            )
        }

        composable(
            route = NavRoutes.GAME_TABLE,
            arguments = listOf(navArgument("roomCode") { type = NavType.StringType })
        ) { backStack ->
            val code = backStack.arguments?.getString("roomCode") ?: ""
            GameTableScreen(
                roomCode = code,
                ui = ui,
                onRefresh = { vm.refreshGameState(code) },
                onSelectTrump = vm::selectTrump,
                onCardClick = vm::onCardTapped,
                onSendReaction = vm::sendReaction,
                onSendChat = vm::sendQuickChat,
                onRoundComplete = { navController.navigate(NavRoutes.ROUND_RESULT) },
                onLeave = {
                    vm.leaveRoom { navController.popBackStack(NavRoutes.HOME, false) }
                },
                onDismissError = vm::clearError
            )
        }

        composable(NavRoutes.ROUND_RESULT) {
            RoundResultScreen(
                ui = ui,
                onContinueVote = {
                    vm.castVote(
                        decision = "CONTINUE",
                        onResolvedContinue = {
                            val code = ui.gameState?.roomCode
                            if (!code.isNullOrBlank()) {
                                navController.navigate(NavRoutes.game(code)) {
                                    popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                                    launchSingleTop = true
                                }
                            }
                        },
                        onEnded = {
                            navController.navigate(NavRoutes.FINAL_RESULT) {
                                popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                                launchSingleTop = true
                            }
                        }
                    )
                },
                onEndVote = {
                    vm.castVote(
                        decision = "END",
                        onResolvedContinue = {
                            val code = ui.gameState?.roomCode
                            if (!code.isNullOrBlank()) {
                                navController.navigate(NavRoutes.game(code)) {
                                    popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                                    launchSingleTop = true
                                }
                            }
                        },
                        onEnded = {
                            navController.navigate(NavRoutes.FINAL_RESULT) {
                                popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                                launchSingleTop = true
                            }
                        }
                    )
                },
                onHostEndSession = {
                    vm.endSessionByHost {
                        navController.navigate(NavRoutes.FINAL_RESULT) {
                            popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                            launchSingleTop = true
                        }
                    }
                },
                onSessionContinued = { code ->
                    navController.navigate(NavRoutes.game(code)) {
                        popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                        launchSingleTop = true
                    }
                },
                onSessionEnded = {
                    navController.navigate(NavRoutes.FINAL_RESULT) {
                        popUpTo(NavRoutes.ROUND_RESULT) { inclusive = true }
                        launchSingleTop = true
                    }
                }
            )
        }

        composable(NavRoutes.FINAL_RESULT) {
            FinalResultScreen(
                ui = ui,
                onReturnLobby = {
                    val code = ui.currentRoom?.roomCode ?: ui.finalSummary?.roomCode
                    if (!code.isNullOrBlank()) {
                        navController.navigate(NavRoutes.lobby(code)) {
                            popUpTo(NavRoutes.HOME) { inclusive = false }
                        }
                    } else {
                        navController.popBackStack(NavRoutes.HOME, false)
                    }
                },
                onHome = { navController.popBackStack(NavRoutes.HOME, false) }
            )
        }

        composable(NavRoutes.PRACTICE) {
            PracticeScreen(
                ui = ui,
                onBack = { navController.popBackStack() },
                onDismissError = vm::clearError,
                onStartPractice = { diff ->
                    vm.createPracticeRoom(diff) { code ->
                        navController.navigate(NavRoutes.game(code)) {
                            popUpTo(NavRoutes.PRACTICE) { inclusive = true }
                        }
                    }
                }
            )
        }

        composable(NavRoutes.MATCH_HISTORY) {
            MatchHistoryScreen(ui = ui, onBack = { navController.popBackStack() })
        }

        composable(NavRoutes.STATS) {
            StatsScreen(ui = ui, onBack = { navController.popBackStack() })
        }

        composable(NavRoutes.LEADERBOARD) {
            LeaderboardScreen(ui = ui, onBack = { navController.popBackStack() })
        }

        composable(NavRoutes.SETTINGS) {
            SettingsScreen(
                ui = ui,
                onBack = { navController.popBackStack() },
                onSoundChange = vm::setSoundEnabled,
                onHapticsChange = vm::setHapticsEnabled,
                onSaveServerUrl = vm::updateServerBaseUrl
            )
        }
    }
}
