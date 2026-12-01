package io.github.jonitintm.photocap;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.util.Base64;

import androidx.activity.result.ActivityResult;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

import androidx.core.content.FileProvider;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Guardar archivos con el diálogo «Guardar como» de Android (Storage Access Framework).
 *
 * En el WebView de Android las descargas de la web (enlaces con «download») no guardan nada, así que la app usa
 * este plugin: el usuario elige carpeta y nombre en el selector del sistema y los datos se escriben por trozos
 * (un PSD grande no tiene que pasar entero de una vez entre la web y Android). No necesita ningún permiso de
 * almacenamiento: el sistema solo da acceso al archivo que el usuario acaba de crear.
 *
 * Uso desde la web: create({ name, mime }) → { id } · write({ id, data: base64 }) · close({ id }) · abort({ id }).
 *
 * Compartir (WhatsApp, Instagram, Quick Share, correo…): shareCreate({ name }) → { id } · write(…) · shareSend({ id,
 * mime, title }). El archivo se escribe en la caché de la app (nunca en la galería ni en el almacenamiento compartido)
 * y se pasa al menú «Compartir» de Android con permiso de lectura solo para la app elegida (FileProvider).
 */
@CapacitorPlugin(name = "PhotocapFiles")
public class SaveFilePlugin extends Plugin {

    private static final class Open {
        final Uri uri;
        final OutputStream out;
        final File file; // solo al compartir: el archivo temporal de la caché
        Open(Uri uri, OutputStream out) { this(uri, out, null); }
        Open(Uri uri, OutputStream out, File file) { this.uri = uri; this.out = out; this.file = file; }
    }

    private final Map<String, Open> open = new HashMap<>();

    @PluginMethod
    public void create(PluginCall call) {
        String name = call.getString("name", "Photocap");
        String mime = call.getString("mime", "application/octet-stream");
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType(mime == null || mime.isEmpty() ? "application/octet-stream" : mime);
        intent.putExtra(Intent.EXTRA_TITLE, name);
        startActivityForResult(call, intent, "created");
    }

    @ActivityCallback
    private void created(PluginCall call, ActivityResult result) {
        if (call == null) return;
        Intent data = result.getData();
        if (result.getResultCode() != Activity.RESULT_OK || data == null || data.getData() == null) {
            call.reject("Cancelado", "CANCELLED");
            return;
        }
        Uri uri = data.getData();
        try {
            OutputStream out = getContext().getContentResolver().openOutputStream(uri, "wt");
            if (out == null) throw new IllegalStateException("Sin acceso al archivo");
            String id = UUID.randomUUID().toString();
            synchronized (open) { open.put(id, new Open(uri, out)); }
            JSObject ret = new JSObject();
            ret.put("id", id);
            call.resolve(ret);
        } catch (Exception e) {
            call.reject("No se pudo crear el archivo", "OPEN_FAILED", e);
        }
    }

    @PluginMethod
    public void write(PluginCall call) {
        Open o = get(call);
        if (o == null) return;
        String b64 = call.getString("data", "");
        try {
            o.out.write(Base64.decode(b64, Base64.DEFAULT));
            call.resolve();
        } catch (Exception e) {
            call.reject("No se pudo escribir el archivo (¿sin espacio?)", "WRITE_FAILED", e);
        }
    }

    @PluginMethod
    public void close(PluginCall call) {
        Open o = get(call);
        if (o == null) return;
        try {
            o.out.flush();
            o.out.close();
            remove(call);
            JSObject ret = new JSObject();
            ret.put("uri", o.uri.toString());
            call.resolve(ret);
        } catch (Exception e) {
            remove(call);
            call.reject("No se pudo terminar de guardar el archivo", "CLOSE_FAILED", e);
        }
    }

    /** Si algo falla a medias, se borra el archivo incompleto para no dejar un archivo roto que parezca bueno. */
    @PluginMethod
    public void abort(PluginCall call) {
        Open o = get(call);
        if (o == null) return;
        try { o.out.close(); } catch (Exception ignored) { }
        if (o.file != null) { o.file.delete(); remove(call); call.resolve(); return; } // temporal de compartir
        try { DocumentsContract.deleteDocument(getContext().getContentResolver(), o.uri); } catch (Exception ignored) { }
        remove(call);
        call.resolve();
    }

    @PluginMethod
    public void shareCreate(PluginCall call) {
        String name = call.getString("name", "Photocap.png");
        // nombre seguro (sin barras ni caracteres raros) dentro de cache/share
        String safe = name.replaceAll("[^A-Za-z0-9._ -]", "_");
        if (safe.isEmpty()) safe = "Photocap.png";
        try {
            File dir = new File(getContext().getCacheDir(), "share");
            if (!dir.exists() && !dir.mkdirs()) throw new IllegalStateException("Sin carpeta temporal");
            File[] old = dir.listFiles(); // lo que se compartió antes ya no hace falta
            if (old != null) for (File f : old) f.delete();
            File f = new File(dir, safe);
            OutputStream out = new FileOutputStream(f);
            String id = UUID.randomUUID().toString();
            synchronized (open) { open.put(id, new Open(Uri.fromFile(f), out, f)); }
            JSObject ret = new JSObject();
            ret.put("id", id);
            call.resolve(ret);
        } catch (Exception e) {
            call.reject("No se pudo preparar el archivo para compartir", "SHARE_FAILED", e);
        }
    }

    @PluginMethod
    public void shareSend(PluginCall call) {
        Open o = get(call);
        if (o == null) return;
        try {
            o.out.flush();
            o.out.close();
            remove(call);
            if (o.file == null) throw new IllegalStateException("No es un archivo para compartir");
            Uri uri = FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", o.file);
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType(call.getString("mime", "image/png"));
            send.putExtra(Intent.EXTRA_STREAM, uri);
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            Intent chooser = Intent.createChooser(send, call.getString("title", "Compartir"));
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            getActivity().startActivity(chooser);
            call.resolve();
        } catch (Exception e) {
            remove(call);
            call.reject("No se pudo compartir", "SHARE_FAILED", e);
        }
    }

    private Open get(PluginCall call) {
        String id = call.getString("id", "");
        Open o;
        synchronized (open) { o = open.get(id); }
        if (o == null) call.reject("Archivo no abierto", "NOT_OPEN");
        return o;
    }

    private void remove(PluginCall call) {
        synchronized (open) { open.remove(call.getString("id", "")); }
    }
}
