package com.chiibhai.cardgame.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.BrandLogo
import com.chiibhai.cardgame.ui.components.ErrorBanner
import com.chiibhai.cardgame.ui.components.GoldButton
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

@Composable
fun ChooseNameScreen(
    ui: AppUiState,
    onDismissError: () -> Unit,
    onSaveName: (String) -> Unit
) {
    var name by remember { mutableStateOf("") }

    TableBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            BrandLogo()
            Spacer(Modifier.height(22.dp))
            Text(
                "Choose Your Player Name",
                style = MaterialTheme.typography.titleLarge,
                color = Gold,
                fontWeight = FontWeight.Bold
            )
            Spacer(Modifier.height(8.dp))
            Text(
                "We don't take your Google name or profile photo. Pick the nickname friends will see at the card table.",
                color = TextMuted,
                fontSize = 13.sp,
                textAlign = TextAlign.Center
            )
            Spacer(Modifier.height(16.dp))
            if (ui.errorMessage != null) {
                ErrorBanner(ui.errorMessage, onDismissError)
                Spacer(Modifier.height(8.dp))
            }
            OutlinedTextField(
                value = name,
                onValueChange = { if (it.length <= 30) name = it },
                placeholder = { Text("Enter nickname", color = TextMuted) },
                singleLine = true,
                shape = RoundedCornerShape(14.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Gold,
                    unfocusedBorderColor = Gold.copy(alpha = 0.45f),
                    focusedTextColor = OffWhite,
                    unfocusedTextColor = OffWhite,
                    cursorColor = Gold
                ),
                modifier = Modifier.fillMaxWidth()
            )
            Spacer(Modifier.height(18.dp))
            GoldButton(
                text = if (ui.isLoading) "Saving..." else "Save Name & Enter Game",
                enabled = !ui.isLoading && name.trim().length >= 2,
                onClick = { onSaveName(name) },
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}
