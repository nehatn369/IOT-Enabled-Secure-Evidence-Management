document.addEventListener('DOMContentLoaded', function () {
    function refreshMonitor() {
        fetch('/monitor/status')
            .then(response => response.json())
            .then(data => {
                const sensor = document.querySelector('.dashboard-widget:nth-child(1)');
                const camera = document.querySelector('.dashboard-widget:nth-child(2)');
                const azure = document.querySelector('.dashboard-widget:nth-child(3)');
                if (sensor) sensor.textContent = data.sensor_status;
                if (camera) camera.textContent = data.camera_status;
                if (azure) azure.textContent = 'Connected';
            })
            .catch(() => {
                console.warn('Unable to refresh monitoring panel.');
            });
    }

    if (window.location.pathname === '/dashboard') {
        refreshMonitor();
        setInterval(refreshMonitor, 5000);
    }
});
