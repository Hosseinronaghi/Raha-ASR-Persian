package com.raha.voice;
import android.Manifest;
import android.content.pm.PackageManager;
import android.inputmethodservice.InputMethodService;
import android.text.InputType;
import android.view.*;
import android.view.inputmethod.*;
import android.webkit.*;
import android.widget.*;
public class Keyboard extends InputMethodService {
 WebView view;FrameLayout frame;Button locked;
 @Override public boolean onEvaluateFullscreenMode(){return false;}
 @Override public View onCreateInputView(){
  frame=new FrameLayout(this);
  view=LocalPage.open(this,new Bridge(),new WebChromeClient(){
   @Override public void onPermissionRequest(PermissionRequest r){
    if(isInputViewShown()&&LocalPage.allowed(r)&&checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)LocalPage.allow(r);else r.deny();
   }
  },true);
  frame.addView(view,new FrameLayout.LayoutParams(-1,(int)(275*getResources().getDisplayMetrics().density)));
  locked=new Button(this);locked.setText("فیلد محافظت‌شده • Switch keyboard");locked.setOnClickListener(v->picker());frame.addView(locked,new FrameLayout.LayoutParams(-1,-2));return frame;
 }
 void picker(){getSystemService(InputMethodManager.class).showInputMethodPicker();}
 boolean restricted(){
  EditorInfo e=getCurrentInputEditorInfo();if(e==null)return true;
  int v=e.inputType&(InputType.TYPE_MASK_CLASS|InputType.TYPE_MASK_VARIATION);
  return v==0x81||v==0x91||v==0xe1||v==0x12||e.inputType==0;
 }
 public class Bridge {
  @JavascriptInterface public void insert(String text){view.post(()->{
   InputConnection ic=getCurrentInputConnection();
   if(isInputViewShown()&&!restricted()&&ic!=null)ic.commitText(text,1);
  });}
  @JavascriptInterface public void switchKeyboard(){view.post(()->picker());}
 }
 void reset(){if(view!=null)view.evaluateJavascript("window.rvKeyboardReset && rvKeyboardReset()",null);}
 @Override public void onStartInputView(EditorInfo info,boolean restart){
  super.onStartInputView(info,restart);reset();
  locked.setVisibility(restricted()?View.VISIBLE:View.GONE);view.setVisibility(restricted()?View.GONE:View.VISIBLE);
 }
 @Override public void onFinishInputView(boolean finishing){reset();super.onFinishInputView(finishing);}
 @Override public void onDestroy(){if(view!=null)view.destroy();super.onDestroy();}
}
