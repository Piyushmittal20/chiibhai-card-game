package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.MeetingRoom
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.*
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun JoinRoomScreen(
    ui: AppUiState,
    onBack: () -> Unit,
    onDismissError: () -> Unit,
    onJoin: (String) -> Unit
) {
    var code by remember { mutableStateOf("") }

    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Join Room", onBack = onBack)
            if (ui.errorMessage != null) ErrorBanner(ui.errorMessage, onDismissError)

            Column(
                modifier = Modifier.fillMaxSize().padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Spacer(Modifier.height(16.dp))
                Text("Enter 6-Character Room Code", color = Gold, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                Text(
                    "Ask your host to share the invite code from their CHII BHAI lobby.",
                    color = TextMuted,
                    fontSize = 13.sp,
                    textAlign = TextAlign.Center
                )
                OutlinedTextField(
                    value = code,
                    onValueChange = { if (it.length <= 8) code = it.uppercase() },
                    placeholder = { Text("E.G. AB7K2Q", color = TextMuted) },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                    textStyle = LocalTextStyle.current.copy(
                        fontSize = 24.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 4.sp,
                        textAlign = TextAlign.Center,
                        color = Gold
                    ),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = Gold,
                        unfocusedBorderColor = Gold.copy(alpha = 0.4f),
                        cursorColor = Gold,
                        focusedContainerColor = DarkGreen.copy(alpha = 0.7f),
                        unfocusedContainerColor = DarkGreen.copy(alpha = 0.5f)
                    ),
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.weight(1f))
                GoldButton(
                    text = if (ui.isLoading) "Joining..." else "Join Room",
                    icon = Icons.Default.MeetingRoom,
                    enabled = !ui.isLoading && code.trim().length >= 4,
                    onClick = { onJoin(code) },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        }
    }
}
