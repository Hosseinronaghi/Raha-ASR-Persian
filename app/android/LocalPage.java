package com.raha.voice;
import android.content.*;
import android.net.Uri;
import android.webkit.*;
import java.io.*;
import java.util.*;
class LocalPage extends WebViewClient {
 static final String HOST="voice.raha.invalid",BASE="https://"+HOST+"/";
 final Context ctx;
 LocalPage(Context c){ctx=c;}
 static WebView open(Context context,Object api,WebChromeClient chrome,boolean ime){
   WebView v=new WebView(context);
   WebSettings s=v.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
   s.setMediaPlaybackRequiresUserGesture(false);s.setAllowFileAccess(false);s.setAllowContentAccess(false);
   s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
   v.setWebViewClient(new LocalPage(context));v.setWebChromeClient(chrome);
   v.addJavascriptInterface(api,"Raha");
   v.loadUrl(BASE+"index.html"+(ime?"?ime":""));return v;
 }
 @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest req){return true;}
 @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest req){
   Uri u=req.getUrl();
   if("https".equals(u.getScheme())&&HOST.equals(u.getHost())){
     String path=u.getPath().substring(1);
     if(path.matches("(data/)?[A-Za-z0-9_.-]+")&&!path.contains(".."))try{
       String mime=path.endsWith(".js")?"text/javascript":path.endsWith(".css")?"text/css":path.endsWith(".html")?"text/html":path.endsWith(".woff2")?"font/woff2":path.endsWith(".wasm")?"application/wasm":"application/octet-stream";
       return new WebResourceResponse(mime,mime.startsWith("text/")?"UTF-8":null,ctx.getAssets().open(path));
     } catch(IOException ignored){}
   }
   if(u.toString().matches("https://huggingface[.]co/ggerganov/whisper[.]cpp/resolve/main/ggml-(base|small)-q5_1[.]bin"))return null;
   if(u.toString().matches("https://raw[.]githubusercontent[.]com/dkaraush/tinyasr/39021c5372df3d311c9968583c60331e03ab097b/models/[a-z0-9-]+[.]tzf[.]gz"))return null;
   return new WebResourceResponse("text/plain","UTF-8",403,"Blocked",null,new ByteArrayInputStream(new byte[0]));
 }
 static boolean allowed(PermissionRequest r){
   return HOST.equals(r.getOrigin().getHost())&&Arrays.asList(r.getResources()).contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE);
 }
 static void allow(PermissionRequest r){r.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});}
}
