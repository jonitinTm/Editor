package io.github.jonitintm.photocap;

import android.content.Intent;
import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        // plugins propios de la app (los de npm se registran solos)
        registerPlugin(SaveFilePlugin.class);
        super.onCreate(savedInstanceState);
        // la app se ha abierto con «Compartir → Photocap», «Abrir con» o «Editar con»
        SaveFilePlugin.receive(this, getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        // ya estaba abierta (launchMode singleTask): la foto llega aquí
        SaveFilePlugin.receive(this, intent);
    }
}
