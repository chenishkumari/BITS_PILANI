import React, { useMemo } from 'react';
import { Platform, View, Text } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { WebView } from 'react-native-webview';

// Update this to your PC's LAN IP so Expo Go on your phone can reach it.
// Example: const DASHBOARD_URL = 'http://192.168.1.50:8000/';
const DEFAULT_LOCAL_URL = 'http://localhost:8000/';
const DASHBOARD_URL = process.env.EXPO_PUBLIC_DASHBOARD_URL ?? DEFAULT_LOCAL_URL;

export default function App() {
  const uri = useMemo(() => {
    // On device, localhost points to the phone, not your PC. Use LAN IP.
    if (Platform.OS === 'android' || Platform.OS === 'ios') {
      // Replace with your PC's LAN IP if needed.
      // For now, keep DEFAULT_LOCAL_URL; user will adjust.
      return DASHBOARD_URL;
    }
    return DASHBOARD_URL;
  }, []);

  if (!uri) {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
        <Text>Dashboard URL not configured.</Text>
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <StatusBar style="auto" />
      <WebView
        source={{ uri }}
        startInLoadingState
        javaScriptEnabled
        domStorageEnabled
        allowsInlineMediaPlayback
        mediaPlaybackRequiresUserAction={false}
        originWhitelist={["*"]}
        onError={(syntheticEvent) => {
          const { nativeEvent } = syntheticEvent;
          console.warn('WebView error:', nativeEvent);
        }}
      />
    </View>
  );
}
