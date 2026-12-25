package com.chiibhai.cardgame.ui.screens

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.VerifiedUser
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.chiibhai.cardgame.ui.components.BrandLogo
import com.chiibhai.cardgame.ui.components.ErrorBanner
import com.chiibhai.cardgame.ui.components.TableBackground
import com.chiibhai.cardgame.ui.theme.*
import com.chiibhai.cardgame.viewmodel.AppUiState

/**
 * Mandatory Google Sign-In Screen.
 * NO Guest Login option is provided, per CHII BHAI security requirements.
 */
@Composable
fun GoogleLoginScreen(
    ui: AppUiState,
    onDismissError: () -> Unit,
    onGoogleSignIn: (Context) -> Unit
) {
    val context = LocalContext.current

    TableBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            Spacer(Modifier.height(16.dp))

            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                BrandLogo()
                Spacer(Modifier.height(22.dp))
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = DarkGreen.copy(alpha = 0.65f),
                    border = BorderStroke(1.dp, Gold.copy(alpha = 0.35f))
                ) {
                    Text(
                        text = "♠  ♥  ♦  ♣\nFour friends • Two teams • Classic Court Piece",
                        color = OffWhite,
                        fontSize = 14.sp,
                        lineHeight = 22.sp,
                        textAlign = TextAlign.Center,
                        modifier = Modifier.padding(horizontal = 22.dp, vertical = 14.dp)
                    )
                }
            }

            Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth()) {
                if (ui.errorMessage != null) {
                    ErrorBanner(ui.errorMessage, onDismissError)
                    Spacer(Modifier.height(10.dp))
                }

                Button(
                    onClick = { onGoogleSignIn(context) },
                    enabled = !ui.isLoading,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(56.dp),
                    shape = RoundedCornerShape(16.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = OffWhite,
                        contentColor = DarkGreen
                    ),
                    elevation = ButtonDefaults.buttonElevation(defaultElevation = 6.dp)
                ) {
                    if (ui.isLoading) {
                        CircularProgressIndicator(
                            color = DarkGreen,
                            strokeWidth = 2.5.dp,
                            modifier = Modifier.size(22.dp)
                        )
                        Spacer(Modifier.width(10.dp))
                        Text("Signing in...", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    } else {
                        Text("G", color = CardRed, fontWeight = FontWeight.ExtraBold, fontSize = 20.sp)
                        Spacer(Modifier.width(12.dp))
                        Text("Continue with Google", fontWeight = FontWeight.Bold, fontSize = 16.sp)
                    }
                }

                Spacer(Modifier.height(14.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        Icons.Default.VerifiedUser,
                        contentDescription = null,
                        tint = Gold,
                        modifier = Modifier.size(14.dp)
                    )
                    Spacer(Modifier.width(6.dp))
                    Text(
                        text = "Secure Google account sign-in required",
                        color = TextMuted,
                        fontSize = 12.sp
                    )
                }
            }
        }
    }
}
