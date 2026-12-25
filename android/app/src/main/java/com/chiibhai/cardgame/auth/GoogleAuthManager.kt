package com.chiibhai.cardgame.auth

import android.content.Context
import androidx.credentials.ClearCredentialStateRequest
import androidx.credentials.CredentialManager
import androidx.credentials.CustomCredential
import androidx.credentials.GetCredentialRequest
import androidx.credentials.exceptions.GetCredentialException
import com.chiibhai.cardgame.BuildConfig
import com.google.android.libraries.identity.googleid.GetGoogleIdOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import com.google.android.libraries.identity.googleid.GoogleIdTokenParsingException

sealed class GoogleSignInResult {
    data class Success(val idToken: String) : GoogleSignInResult()
    data class Error(val message: String) : GoogleSignInResult()
}

/**
 * Mandatory Google Sign-In powered by Android Credential Manager.
 * Reads the Web Client ID from BuildConfig (populated from local.properties / gradle.properties).
 * Never hardcodes credentials.
 */
class GoogleAuthManager(context: Context) {
    private val credentialManager = CredentialManager.create(context)

    suspend fun signIn(activityContext: Context): GoogleSignInResult {
        val clientId = BuildConfig.GOOGLE_WEB_CLIENT_ID.trim()
        if (clientId.isBlank() || clientId.startsWith("YOUR_GOOGLE_WEB_CLIENT_ID")) {
            return GoogleSignInResult.Error(
                "Google Web Client ID is not configured. Add GOOGLE_WEB_CLIENT_ID to android/local.properties. See docs/GOOGLE_LOGIN_SETUP.md."
            )
        }

        val googleIdOption = GetGoogleIdOption.Builder()
            .setFilterByAuthorizedAccounts(false)
            .setServerClientId(clientId)
            .setAutoSelectEnabled(false)
            .build()

        val request = GetCredentialRequest.Builder()
            .addCredentialOption(googleIdOption)
            .build()

        return try {
            val result = credentialManager.getCredential(
                request = request,
                context = activityContext
            )
            val credential = result.credential
            if (credential is CustomCredential &&
                credential.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL
            ) {
                val googleCred = GoogleIdTokenCredential.createFrom(credential.data)
                GoogleSignInResult.Success(googleCred.idToken)
            } else {
                GoogleSignInResult.Error("Unexpected credential type received from Google.")
            }
        } catch (e: GoogleIdTokenParsingException) {
            GoogleSignInResult.Error("Could not parse Google ID token: ${e.message}")
        } catch (e: GetCredentialException) {
            GoogleSignInResult.Error(e.errorMessage?.toString() ?: "Google Sign-In cancelled or failed.")
        } catch (e: Exception) {
            GoogleSignInResult.Error(e.message ?: "Google Sign-In failed.")
        }
    }

    suspend fun signOut() {
        try {
            credentialManager.clearCredentialState(ClearCredentialStateRequest())
        } catch (_: Exception) {
            // Safe to ignore on logout
        }
    }
}
