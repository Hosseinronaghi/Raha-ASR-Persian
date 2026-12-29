package com.raha.voice;
import android.Manifest;
import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.*;
import android.view.*;
import android.widget.Toast;
import java.io.*;
import java.nio.charset.StandardCharsets;

public class Main extends Activity {
 WebView view;PermissionRequest pending;ValueCallback<Uri[]> choose;String export;
 static final int REQUEST=50,PICK=51,SAVE=52,ENABLE=53;
 boolean granted(){return checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED;}
 void ask(int request){requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},request);}
 @Override public void onCreate(Bundle state){
  super.onCreate(state);
  view=LocalPage.open(this,new Bridge(),new WebChromeClient(){
   @Override public void onPermissionRequest(PermissionRequest r){
    if(!LocalPage.allowed(r)||pending!=null){r.deny();return;}
    if(granted())LocalPage.allow(r);else{pending=r;ask(REQUEST);}
   }
   @Override public void onPermissionRequestCanceled(PermissionRequest r){if(r==pending)pending=null;}
   @Override public boolean onShowFileChooser(WebView web,ValueCallback<Uri[]> cb,FileChooserParams params){
    if(choose!=null)choose.onReceiveValue(null);choose=cb;
    Intent picker=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
    try{startActivityForResult(picker,PICK);}catch(Exception e){choose=null;cb.onReceiveValue(null);}return true;
   }
  },false);
  view.setOnApplyWindowInsetsListener((w,in)->{
    w.setPadding(in.getSystemWindowInsetLeft(),in.getSystemWindowInsetTop(),in.getSystemWindowInsetRight(),in.getSystemWindowInsetBottom());return in.consumeSystemWindowInsets();
  });
  setContentView(view);
 }
 void enable(){startActivity(new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS));}
 public class Bridge {
  @JavascriptInterface public void settings(){runOnUiThread(()->{if(granted())enable();else ask(ENABLE);});}
  @JavascriptInterface public void save(String name,String value){
   if(!name.matches("RahaVoice-[0-9]+[.](srt|vtt|txt|json)"))return;
   runOnUiThread(()->{
    if(export!=null)return;export=value;
    try{startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,name),SAVE);}
    catch(Exception e){export=null;report(false);}
   });
  }
 }
 void report(boolean ok){runOnUiThread(()->Toast.makeText(this,ok?"Saved • ذخیره شد":"Save failed • خطای ذخیره",Toast.LENGTH_SHORT).show());}
 @Override public void onRequestPermissionsResult(int code,String[] p,int[] g){
  super.onRequestPermissionsResult(code,p,g);
  if(code==REQUEST&&pending!=null){if(granted())LocalPage.allow(pending);else pending.deny();pending=null;}
  if(code==ENABLE&&granted())enable();
 }
 @Override public void onActivityResult(int code,int result,Intent data){
  super.onActivityResult(code,result,data);
  Uri uri=result==RESULT_OK&&data!=null?data.getData():null;
  if(uri!=null&&!"content".equals(uri.getScheme()))uri=null;
  final Uri target=uri;
  if(code==PICK&&choose!=null){choose.onReceiveValue(uri==null?null:new Uri[]{uri});choose=null;}
  if(code==SAVE){
   final String s=export;export=null;
   if(s!=null&&target!=null)new Thread(()->{
    try(OutputStream os=getContentResolver().openOutputStream(target,"wt")){os.write(s.getBytes(StandardCharsets.UTF_8));os.flush();}
    catch(Exception e){report(false);return;}report(true);
   }).start();
  }
 }
 @Override protected void onStop(){view.evaluateJavascript("window.rvStop && rvStop()",null);super.onStop();}
 @Override protected void onDestroy(){view.destroy();super.onDestroy();}
}
