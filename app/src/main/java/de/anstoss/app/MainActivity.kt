package de.anstoss.app

import android.app.Activity
import android.os.Bundle
import android.webkit.WebView
import android.webkit.WebViewClient

class MainActivity : Activity() {
  private lateinit var web: WebView

  override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    web = WebView(this)
    web.settings.javaScriptEnabled = true
    web.settings.domStorageEnabled = true
    web.webViewClient = WebViewClient()
    web.loadUrl("file:///android_asset/index.html")
    setContentView(web)
  }

  @Deprecated("Zurueck-Taste an die App weitergeben")
  override fun onBackPressed() {
    web.evaluateJavascript("window.androidBack ? window.androidBack() : false") { handled ->
      if (handled != "true") finish()
    }
  }
}
