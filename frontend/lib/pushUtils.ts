export function urlBase64ToUint8Array(base64String: string) {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/\-/g, '+')
        .replace(/_/g, '/');

    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);

    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

export async function subscribeToPushNotifications() {
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
        throw new Error("Push no soportado en este navegador.");
    }
    
    const permission = await Notification.requestPermission();
    if (permission !== 'granted') {
        throw new Error("Permiso de notificaciones denegado.");
    }

    // Register active Service Worker globally in NextJs public
    const registration = await navigator.serviceWorker.register('/sw.js');
    
    // Obtener public key desde FastAPI
    const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    const resKey = await fetch(`${API_URL}/api/notifications/public-key`);
    if (!resKey.ok) throw new Error("No se pudo obtener VAPID public key");
    
    const { publicKey } = await resKey.json();
    const applicationServerKey = urlBase64ToUint8Array(publicKey);

    // Wait until it's active
    await navigator.serviceWorker.ready;

    // Obtener actual
    let subscription = await registration.pushManager.getSubscription();
    if (!subscription) {
        subscription = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey
        });
    }

    // Enviar a FastAPI DB
    const resSub = await fetch(`${API_URL}/api/notifications/subscribe`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(subscription)
    });

    if (!resSub.ok) {
        throw new Error("No se pudo guardar la suscripcion en la BDD.");
    }

    return true;
}
