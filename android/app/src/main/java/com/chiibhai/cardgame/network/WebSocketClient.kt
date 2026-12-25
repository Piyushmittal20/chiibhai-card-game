package com.chiibhai.cardgame.network

import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONObject

class ChiiBhaiWebSocketClient {
    private var webSocket: WebSocket? = null

    private val _events = MutableSharedFlow<JSONObject>(extraBufferCapacity = 64)
    val events: SharedFlow<JSONObject> = _events

    private val _connected = MutableStateFlow(false)
    val connected: StateFlow<Boolean> = _connected

    fun connect(wsUrl: String) {
        disconnect()
        val request = Request.Builder().url(wsUrl).build()
        webSocket = NetworkModule.okHttpClient.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                _connected.value = true
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                try {
                    _events.tryEmit(JSONObject(text))
                } catch (_: Exception) {
                    // Ignore malformed frame
                }
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                _connected.value = false
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                _connected.value = false
            }
        })
    }

    fun sendReaction(emoji: String) {
        val json = JSONObject().put("type", "reaction").put("emoji", emoji)
        webSocket?.send(json.toString())
    }

    fun sendChat(message: String) {
        val json = JSONObject().put("type", "chat").put("message", message)
        webSocket?.send(json.toString())
    }

    fun requestSync() {
        webSocket?.send(JSONObject().put("type", "sync").toString())
    }

    fun disconnect() {
        webSocket?.close(1000, "Client closing")
        webSocket = null
        _connected.value = false
    }
}
