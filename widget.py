import os, re, sys, json

mode = sys.argv[1] if len(sys.argv) > 1 else "add"
cfg = json.load(open("capacitor.config.json"))
PKG = cfg["appId"]
BASE = "android/app/src/main"
JDIR = os.path.join(BASE, "java", *PKG.split("."))
RES = os.path.join(BASE, "res")
MANIFEST = os.path.join(BASE, "AndroidManifest.xml")
START = "<!-- work-widget-start -->"
END = "<!-- work-widget-end -->"
FILES = [os.path.join(JDIR, n) for n in ("WidgetUtil.java", "WorkWidget.java", "WidgetBridge.java")] + [
    os.path.join(RES, "layout", "widget_work.xml"), os.path.join(RES, "drawable", "widget_bg.xml"),
    os.path.join(RES, "xml", "work_widget_info.xml")]

def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)

def strip_manifest():
    m = open(MANIFEST, encoding="utf-8").read()
    m = re.sub(re.escape(START) + r".*?" + re.escape(END), "", m, flags=re.S)
    open(MANIFEST, "w", encoding="utf-8").write(m)

MAIN_DEFAULT = "package %s;\n\nimport com.getcapacitor.BridgeActivity;\n\npublic class MainActivity extends BridgeActivity {}\n" % PKG

if mode == "remove":
    for f in FILES:
        if os.path.exists(f):
            os.remove(f)
    w(os.path.join(JDIR, "MainActivity.java"), MAIN_DEFAULT)
    strip_manifest()
    print("widget removed")
    sys.exit(0)

util = """package %(p)s;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.SystemClock;
import android.view.View;
import android.widget.RemoteViews;

class WidgetUtil {
    static final String PREFS = "work_widget";

    static long num(String s) {
        try {
            return Long.parseLong(s);
        } catch (Exception e) {
            return 0L;
        }
    }

    static void countdown(RemoteViews v, int viewId, long target) {
        long now = System.currentTimeMillis();
        if (target > now && Build.VERSION.SDK_INT >= 24) {
            v.setViewVisibility(viewId, View.VISIBLE);
            v.setChronometerCountDown(viewId, true);
            v.setChronometer(viewId, SystemClock.elapsedRealtime() + (target - now), null, true);
        } else {
            v.setViewVisibility(viewId, View.GONE);
        }
    }

    static void fill(Context c, AppWidgetManager m, int[] ids) {
        SharedPreferences sp = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        for (int id : ids) {
            RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_work);
            v.setTextViewText(R.id.w_t, sp.getString("t", "work"));
            v.setTextViewText(R.id.w_cnt, sp.getString("cnt", "Open the app once to load"));
            v.setTextViewText(R.id.w_r, sp.getString("r", ""));
            v.setTextViewText(R.id.w_a, sp.getString("a", ""));
            countdown(v, R.id.w_c1, num(sp.getString("rt", "0")));
            countdown(v, R.id.w_c2, num(sp.getString("at", "0")));
            Intent in = new Intent(c, MainActivity.class);
            in.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pi = PendingIntent.getActivity(c, 0, in, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            v.setOnClickPendingIntent(R.id.w_root, pi);
            m.updateAppWidget(id, v);
        }
    }
}
""" % {"p": PKG}

provider = """package %(p)s;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;

public class WorkWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        WidgetUtil.fill(c, m, ids);
    }
}
""" % {"p": PKG}

bridge = """package %(p)s;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.util.Iterator;

@CapacitorPlugin(name = "WidgetBridge")
public class WidgetBridge extends Plugin {
    @PluginMethod
    public void update(PluginCall call) {
        Context c = getContext();
        SharedPreferences.Editor e = c.getSharedPreferences(WidgetUtil.PREFS, Context.MODE_PRIVATE).edit();
        JSObject d = call.getData();
        Iterator<String> it = d.keys();
        while (it.hasNext()) {
            String k = it.next();
            e.putString(k, d.optString(k, ""));
        }
        e.apply();
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, WorkWidget.class));
        if (ids != null && ids.length > 0) {
            Intent i = new Intent(c, WorkWidget.class);
            i.setAction(AppWidgetManager.ACTION_APPWIDGET_UPDATE);
            i.putExtra(AppWidgetManager.EXTRA_APPWIDGET_IDS, ids);
            c.sendBroadcast(i);
        }
        call.resolve();
    }
}
""" % {"p": PKG}

main = """package %(p)s;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(WidgetBridge.class);
        super.onCreate(savedInstanceState);
    }
}
""" % {"p": PKG}

layout = '''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/w_root"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:padding="12dp"
    android:background="@drawable/widget_bg">
    <TextView android:id="@+id/w_t" android:layout_width="match_parent" android:layout_height="wrap_content" android:textSize="14sp" android:textStyle="bold" android:textColor="#FFFFFF" android:maxLines="1" android:ellipsize="end"/>
    <TextView android:id="@+id/w_cnt" android:layout_width="match_parent" android:layout_height="wrap_content" android:layout_marginTop="4dp" android:textSize="13sp" android:textColor="#FFFFFF" android:maxLines="1" android:ellipsize="end"/>
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" android:orientation="horizontal" android:layout_marginTop="8dp" android:gravity="center_vertical">
        <TextView android:id="@+id/w_r" android:layout_width="0dp" android:layout_height="wrap_content" android:layout_weight="1" android:textSize="12sp" android:textColor="#CCCCCC" android:maxLines="1" android:ellipsize="end"/>
        <Chronometer android:id="@+id/w_c1" android:layout_width="wrap_content" android:layout_height="wrap_content" android:textSize="13sp" android:textStyle="bold" android:textColor="#FFFFFF"/>
    </LinearLayout>
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" android:orientation="horizontal" android:layout_marginTop="4dp" android:gravity="center_vertical">
        <TextView android:id="@+id/w_a" android:layout_width="0dp" android:layout_height="wrap_content" android:layout_weight="1" android:textSize="12sp" android:textColor="#CCCCCC" android:maxLines="1" android:ellipsize="end"/>
        <Chronometer android:id="@+id/w_c2" android:layout_width="wrap_content" android:layout_height="wrap_content" android:textSize="13sp" android:textStyle="bold" android:textColor="#FFFFFF"/>
    </LinearLayout>
</LinearLayout>
'''

bg = ('<?xml version="1.0" encoding="utf-8"?>\n<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
      '    <solid android:color="#F2000000"/>\n    <corners android:radius="20dp"/>\n    <stroke android:width="1dp" android:color="#66FFFFFF"/>\n</shape>\n')

info = ('<?xml version="1.0" encoding="utf-8"?>\n<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android" '
        'android:minWidth="250dp" android:minHeight="110dp" android:minResizeWidth="180dp" android:minResizeHeight="80dp" '
        'android:updatePeriodMillis="1800000" android:initialLayout="@layout/widget_work" '
        'android:resizeMode="horizontal|vertical" android:widgetCategory="home_screen"/>\n')

for name, text in (("WidgetUtil.java", util), ("WorkWidget.java", provider), ("WidgetBridge.java", bridge), ("MainActivity.java", main)):
    w(os.path.join(JDIR, name), text)
w(os.path.join(RES, "layout", "widget_work.xml"), layout)
w(os.path.join(RES, "drawable", "widget_bg.xml"), bg)
w(os.path.join(RES, "xml", "work_widget_info.xml"), info)

recv = START + """
        <receiver android:name=".WorkWidget" android:exported="true" android:label="work">
            <intent-filter><action android:name="android.appwidget.action.APPWIDGET_UPDATE"/></intent-filter>
            <meta-data android:name="android.appwidget.provider" android:resource="@xml/work_widget_info"/>
        </receiver>
        """ + END + "\n    "
strip_manifest()
m = open(MANIFEST, encoding="utf-8").read()
assert "</application>" in m
m = m.replace("</application>", recv + "</application>", 1)
open(MANIFEST, "w", encoding="utf-8").write(m)
print("widget added for package", PKG)
