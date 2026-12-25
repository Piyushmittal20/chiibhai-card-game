package com.chiibhai.cardgame

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.ui.Modifier
import com.chiibhai.cardgame.navigation.ChiiBhaiNavHost
import com.chiibhai.cardgame.ui.theme.ChiiBhaiTheme
import com.chiibhai.cardgame.ui.theme.DarkGreen

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            ChiiBhaiTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = DarkGreen
                ) {
                    ChiiBhaiNavHost()
                }
            }
        }
    }
}
