package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.ChiiBhaiTopBar
import com.chiibhai.cardgame.ui.components.GoldButton
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun SettingsScreen(
    ui: AppUiState,
    onBack: () -> Unit,
    onSoundChange: (Boolean) -> Unit,
    onHapticsChange: (Boolean) -> Unit,
    onSaveServerUrl: (String) -> Unit
) {
    var serverUrl by remember(ui.serverBaseUrl) { mutableStateOf(ui.serverBaseUrl) }

    TableBackground {
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            ChiiBhaiTopBar("Settings", onBack = onBack)
            Column(
                modifier = Modifier.fillMaxSize().padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = DarkGreen.copy(alpha = 0.82f),
                    border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Audio & Feedback", color = Gold, fontWeight = FontWeight.Bold)
                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Column {
                                Text("Sound Effects", color = OffWhite, fontWeight = FontWeight.Medium)
                                Text("Card plays, tricks & round victory tones", color = TextMuted, fontSize = 11.sp)
                            }
                            Switch(checked = ui.soundEnabled, onCheckedChange = onSoundChange)
                        }
                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Column {
                                Text("Haptic Feedback", color = OffWhite, fontWeight = FontWeight.Medium)
                                Text("Subtle vibrations on card taps & wins", color = TextMuted, fontSize = 11.sp)
                            }
                            Switch(checked = ui.hapticsEnabled, onCheckedChange = onHapticsChange)
                        }
                    }
                }

                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = DarkGreen.copy(alpha = 0.82f),
                    border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("Backend Server URL", color = Gold, fontWeight = FontWeight.Bold)
                        Text(
                            "Emulator: http://10.0.2.2:8000/\nPhysical Phone (LAN): http://YOUR_PC_IP:8000/\nInternet: https://your-domain.com/",
                            color = TextMuted,
                            fontSize = 11.sp
                        )
                        OutlinedTextField(
                            value = serverUrl,
                            onValueChange = { serverUrl = it },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        )
                        GoldButton(
                            text = "Save Server URL",
                            onClick = { onSaveServerUrl(serverUrl) },
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                }

                ui.infoMessage?.let {
                    Text(it, color = SuccessGreen, fontSize = 13.sp)
                }
            }
        }
    }
}
