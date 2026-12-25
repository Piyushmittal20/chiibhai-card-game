package com.chiibhai.cardgame.network

import com.chiibhai.cardgame.BuildConfig
import com.chiibhai.cardgame.data.PreferencesManager
import com.chiibhai.cardgame.data.RefreshTokenRequest
import kotlinx.coroutines.runBlocking
import okhttp3.Authenticator
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.Route
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object NetworkModule {
    private lateinit var prefs: PreferencesManager
    private var currentBaseUrl: String = BuildConfig.DEFAULT_BASE_URL
    private var cachedApi: ApiService? = null

    val okHttpClient: OkHttpClient by lazy { buildClient() }

    fun init(preferencesManager: PreferencesManager) {
        prefs = preferencesManager
    }

    private fun buildAuthInterceptor(): Interceptor = Interceptor { chain ->
        val original = chain.request()
        val path = original.url.encodedPath
        val skipAuth = path.endsWith("/auth/google") || path.endsWith("/auth/refresh")
        val token = if (!skipAuth && ::prefs.isInitialized) {
            runBlocking { prefs.getAccessToken() }
        } else null

        val req = if (!token.isNullOrBlank()) {
            original.newBuilder()
                .header("Authorization", "Bearer $token")
                .build()
        } else original
        chain.proceed(req)
    }

    private fun buildTokenAuthenticator(): Authenticator = object : Authenticator {
        override fun authenticate(route: Route?, response: Response): Request? {
            if (responseCount(response) >= 2) return null
            if (!::prefs.isInitialized) return null
            val path = response.request.url.encodedPath
            if (path.endsWith("/auth/google") || path.endsWith("/auth/refresh")) return null

            val refreshToken = runBlocking { prefs.getRefreshToken() } ?: return null
            return try {
                val refreshApi = Retrofit.Builder()
                    .baseUrl(currentBaseUrl)
                    .addConverterFactory(GsonConverterFactory.create())
                    .client(OkHttpClient.Builder().build())
                    .build()
                    .create(ApiService::class.java)

                val newTokens = runBlocking {
                    refreshApi.refreshToken(RefreshTokenRequest(refreshToken))
                }
                runBlocking { prefs.saveSession(newTokens) }
                response.request.newBuilder()
                    .header("Authorization", "Bearer ${newTokens.accessToken}")
                    .build()
            } catch (_: Exception) {
                runBlocking { prefs.clearSession() }
                null
            }
        }

        private fun responseCount(response: Response): Int {
            var count = 1
            var prior = response.priorResponse
            while (prior != null) {
                count++
                prior = prior.priorResponse
            }
            return count
        }
    }

    private fun buildClient(): OkHttpClient {
        val logging = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BASIC
            else HttpLoggingInterceptor.Level.NONE
        }
        return OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(25, TimeUnit.SECONDS)
            .writeTimeout(25, TimeUnit.SECONDS)
            .addInterceptor(buildAuthInterceptor())
            .authenticator(buildTokenAuthenticator())
            .addInterceptor(logging)
            .build()
    }

    fun getApi(baseUrl: String? = null): ApiService {
        val raw = (baseUrl ?: currentBaseUrl).trim().ifBlank { BuildConfig.DEFAULT_BASE_URL }
        val normalized = if (raw.startsWith("http://") || raw.startsWith("https://")) raw else "http://$raw"
        val target = if (normalized.endsWith("/")) normalized else "$normalized/"
        if (cachedApi == null || target != currentBaseUrl) {
            currentBaseUrl = target
            cachedApi = Retrofit.Builder()
                .baseUrl(target)
                .client(okHttpClient)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(ApiService::class.java)
        }
        return cachedApi!!
    }

    fun buildWebSocketUrl(baseHttpUrl: String, roomCode: String, accessToken: String): String {
        val wsBase = baseHttpUrl
            .trimEnd('/')
            .replaceFirst("^https://".toRegex(), "wss://")
            .replaceFirst("^http://".toRegex(), "ws://")
        return "$wsBase/ws/rooms/${roomCode.uppercase()}?token=$accessToken"
    }
}
