package com.chiibhai.cardgame.utils

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent

object ShareUtils {
    fun shareRoomInvite(context: Context, roomCode: String, hostName: String) {
        val message = "Join my CHII BHAI Court Piece room! 🃏\n\n" +
            "Host: $hostName\n" +
            "Room Code: $roomCode\n\n" +
            "Open CHII BHAI → Join Room → enter $roomCode to pick your team!"
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_SUBJECT, "CHII BHAI Room Invite: $roomCode")
            putExtra(Intent.EXTRA_TEXT, message)
        }
        context.startActivity(Intent.createChooser(intent, "Invite Friends to CHII BHAI"))
    }

    fun copyRoomCode(context: Context, roomCode: String) {
        val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("CHII BHAI Room Code", roomCode))
    }
}
