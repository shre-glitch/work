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
LAYOUTS = ("widget_s", "widget_row", "widget_sq", "widget_work")
FILES = [os.path.join(JDIR, n) for n in ("WidgetUtil.java", "WorkWidget.java", "WidgetBridge.java")] + [
    os.path.join(RES, "layout", n + ".xml") for n in LAYOUTS] + [
    os.path.join(RES, "drawable", "widget_bg.xml"), os.path.join(RES, "xml", "work_widget_info.xml")]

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
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.widget.RemoteViews;
import org.json.JSONObject;

class WidgetUtil {
    static final String PREFS = "work_widget";

    static String get(Context c, String k, String d) {
        SharedPreferences sp = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String s = sp.getString(k, null);
        if (s != null) {
            return s;
        }
        try {
            String j = c.getSharedPreferences("CapacitorStorage", Context.MODE_PRIVATE).getString("work_widget", null);
            if (j != null) {
                return new JSONObject(j).optString(k, d);
            }
        } catch (Exception e) {
            return d;
        }
        return d;
    }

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

    static void refreshAll(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, WorkWidget.class));
        if (ids != null && ids.length > 0) {
            fill(c, m, ids);
        }
    }

    static void fill(Context c, AppWidgetManager m, int[] ids) {
        String pkg = c.getPackageName();
        for (int id : ids) {
            Bundle o = m.getAppWidgetOptions(id);
            int w = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 250);
            int h = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 110);
            RemoteViews v;
            if (w < 110) {
                v = new RemoteViews(pkg, R.layout.widget_s);
                v.setTextViewText(R.id.w_s1, get(c, "s1", "-"));
                v.setTextViewText(R.id.w_s2, get(c, "s2", "-"));
                v.setTextViewText(R.id.w_s3, get(c, "s3", "-"));
            } else if (h < 80) {
                v = new RemoteViews(pkg, R.layout.widget_row);
                v.setTextViewText(R.id.w_cs, get(c, "cs", "Open work once"));
                countdown(v, R.id.w_c0, num(get(c, "nm", "0")));
            } else if (w < 180) {
                v = new RemoteViews(pkg, R.layout.widget_sq);
                v.setTextViewText(R.id.w_t, get(c, "ts", "work"));
                v.setTextViewText(R.id.w_l1, get(c, "l1", "Open work once"));
                v.setTextViewText(R.id.w_l2, get(c, "l2", ""));
                v.setTextViewText(R.id.w_l3, get(c, "l3", ""));
                v.setTextViewText(R.id.w_nl, get(c, "nl", ""));
                countdown(v, R.id.w_c0, num(get(c, "nm", "0")));
            } else {
                v = new RemoteViews(pkg, R.layout.widget_work);
                v.setTextViewText(R.id.w_t, get(c, "t", "work"));
                v.setTextViewText(R.id.w_cnt, get(c, "cnt", "Open work once to load"));
                v.setTextViewText(R.id.w_r, get(c, "r", ""));
                v.setTextViewText(R.id.w_a, get(c, "a", ""));
                countdown(v, R.id.w_c1, num(get(c, "rt", "0")));
                countdown(v, R.id.w_c2, num(get(c, "at", "0")));
            }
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
import android.os.Bundle;

public class WorkWidget extends AppWidgetProvider {
    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        WidgetUtil.fill(c, m, ids);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle options) {
        WidgetUtil.fill(c, m, new int[]{id});
    }
}
""" % {"p": PKG}

bridge = """package %(p)s;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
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
            WidgetUtil.fill(c, m, ids);
        }
        call.resolve();
    }
}
""" % {"p": PKG}

main = """package %(p)s;

import android.content.Context;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(WidgetBridge.class);
        super.onCreate(savedInstanceState);
    }

    @Override
    public void onPause() {
        super.onPause();
        final Context c = getApplicationContext();
        new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
            @Override
            public void run() {
                WidgetUtil.refreshAll(c);
            }
        }, 1500);
    }
}
""" % {"p": PKG}

def tv(i, size, color, bold, top, w0=False):
    return ('    <TextView android:id="@+id/%s" android:layout_width="%s" android:layout_height="wrap_content"%s '
            'android:textSize="%dsp" android:textColor="%s"%s android:maxLines="1" android:ellipsize="end" android:layout_marginTop="%ddp"/>\n'
            % (i, "0dp" if w0 else "match_parent", ' android:layout_weight="1"' if w0 else "", size, color, ' android:textStyle="bold"' if bold else "", top))

def chrono(i, size):
    return ('<Chronometer android:id="@+id/%s" android:layout_width="wrap_content" android:layout_height="wrap_content" '
            'android:textSize="%dsp" android:textStyle="bold" android:textColor="#FFFFFF"/>' % (i, size))

HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android" '
        'android:id="@+id/w_root" android:layout_width="match_parent" android:layout_height="match_parent" '
        'android:background="@drawable/widget_bg" %s>\n')

def row(a, b, top):
    return ('    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" android:orientation="horizontal" '
            'android:layout_marginTop="%ddp" android:gravity="center_vertical">\n        %s\n        %s\n    </LinearLayout>\n' % (top, a.strip(), b))

layout_s = (HEAD % 'android:orientation="vertical" android:gravity="center" android:padding="4dp"'
            + tv("w_s1", 12, "#FFFFFF", True, 0).replace("match_parent", "wrap_content")
            + tv("w_s2", 12, "#FFFFFF", True, 2).replace("match_parent", "wrap_content")
            + tv("w_s3", 12, "#FFFFFF", True, 2).replace("match_parent", "wrap_content") + "</LinearLayout>\n")
layout_row = (HEAD % 'android:orientation="horizontal" android:gravity="center_vertical" android:padding="8dp"'
              + tv("w_cs", 13, "#FFFFFF", True, 0, True) + "    " + chrono("w_c0", 13) + "\n</LinearLayout>\n")
layout_sq = (HEAD % 'android:orientation="vertical" android:padding="10dp"'
             + tv("w_t", 12, "#FFFFFF", True, 0) + tv("w_l1", 12, "#FFFFFF", False, 4) + tv("w_l2", 12, "#FFFFFF", False, 2)
             + tv("w_l3", 12, "#FFFFFF", False, 2) + row(tv("w_nl", 11, "#CCCCCC", False, 0, True), chrono("w_c0", 12), 6) + "</LinearLayout>\n")
layout_work = (HEAD % 'android:orientation="vertical" android:padding="12dp"'
               + tv("w_t", 14, "#FFFFFF", True, 0) + tv("w_cnt", 13, "#FFFFFF", False, 4)
               + row(tv("w_r", 12, "#CCCCCC", False, 0, True), chrono("w_c1", 13), 8)
               + row(tv("w_a", 12, "#CCCCCC", False, 0, True), chrono("w_c2", 13), 4) + "</LinearLayout>\n")

bg = ('<?xml version="1.0" encoding="utf-8"?>\n<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
      '    <solid android:color="#F2000000"/>\n    <corners android:radius="18dp"/>\n    <stroke android:width="1dp" android:color="#66FFFFFF"/>\n</shape>\n')

info = ('<?xml version="1.0" encoding="utf-8"?>\n<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android" '
        'android:minWidth="110dp" android:minHeight="110dp" android:minResizeWidth="40dp" android:minResizeHeight="40dp" '
        'android:targetCellWidth="2" android:targetCellHeight="2" '
        'android:updatePeriodMillis="1800000" android:initialLayout="@layout/widget_sq" '
        'android:resizeMode="horizontal|vertical" android:widgetCategory="home_screen"/>\n')

for name, text in (("WidgetUtil.java", util), ("WorkWidget.java", provider), ("WidgetBridge.java", bridge), ("MainActivity.java", main)):
    w(os.path.join(JDIR, name), text)
for name, text in (("widget_s", layout_s), ("widget_row", layout_row), ("widget_sq", layout_sq), ("widget_work", layout_work)):
    w(os.path.join(RES, "layout", name + ".xml"), text)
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
