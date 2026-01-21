document.addEventListener('DOMContentLoaded', function () {
    const playButton = document.getElementById('playAssistantSound');
    const assistantAudio = document.getElementById('assistantAudio');
    const lottiePlayer = document.getElementById('assistantLottiePlayer');

    if (playButton && assistantAudio && lottiePlayer) {
        // Ensure animation is stopped initially
        lottiePlayer.stop();

        playButton.addEventListener('click', function () {
            if (assistantAudio.paused) {
                assistantAudio.play();
                lottiePlayer.play();
                playButton.innerHTML = '<i class="icon-base ti tabler-pause me-1"></i>Durdur';
            } else {
                assistantAudio.pause();
                lottiePlayer.stop();
                // assistantAudio.currentTime = 0; // Optional: Reset audio to start, keep if desired
                playButton.innerHTML = '<i class="icon-base ti tabler-play me-1"></i>Başlat';
            }
        });

        assistantAudio.addEventListener('ended', function() {
            playButton.innerHTML = '<i class="icon-base ti tabler-play me-1"></i>Başlat';
            lottiePlayer.stop();
            assistantAudio.currentTime = 0; // Reset audio to start
        });

        // Also stop Lottie animation if audio is paused by other means (though less common for this setup)
        assistantAudio.addEventListener('pause', function() {
            if (assistantAudio.paused) { // Check if it's a genuine pause, not just before playing
                 // To avoid stopping lottie when play is clicked and audio is about to start
                if (playButton.innerHTML.includes('tabler-play')) { // If button shows "Başlat", it means audio is not meant to be playing
                    lottiePlayer.stop();
                }
            }
        });

        assistantAudio.addEventListener('play', function() {
            lottiePlayer.play();
        });

    } else {
        if (!playButton) console.error("Play button not found");
        if (!assistantAudio) console.error("Audio element not found");
        if (!lottiePlayer) console.error("Lottie player not found");
    }
});
