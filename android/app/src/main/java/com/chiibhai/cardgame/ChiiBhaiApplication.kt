package com.chiibhai.cardgame

import android.app.Application
import com.chiibhai.cardgame.data.PreferencesManager
import com.chiibhai.cardgame.network.NetworkModule

class ChiiBhaiApplication : Application() {
    lateinit var preferencesManager: PreferencesManager
        private set

    override fun onCreate() {
        super.onCreate()
        preferencesManager = PreferencesManager(this)
        NetworkModule.init(preferencesManager)
    }
}
