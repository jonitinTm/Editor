package io.github.jonitintm.photocap;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        // plugins propios de la app (los de npm se registran solos)
        registerPlugin(SaveFilePlugin.class);
        super.onCreate(savedInstanceState);
    }
}
