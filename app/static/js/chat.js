document.addEventListener('DOMContentLoaded', function () {
    const chatHistoryList = document.querySelector('.chat-history-body ul.chat-history');
    const messageForm = document.getElementById('chatForm'); // Updated selector
    const messageInput = document.getElementById('messageInput'); // Updated selector
    const aiThinkingIndicator = document.getElementById('aiThinkingIndicator');
    const chatHistoryBody = document.querySelector('.chat-history-body');

    if (!messageForm) {
        console.error("Chat form not found. Chat functionality will not work.");
        return;
    }

    const chatId = messageForm.dataset.chatId; // Changed from audioFileId to chatId
    const userAvatarUrl = messageForm.dataset.userAvatarUrl;
    const aiAvatarUrl = messageForm.dataset.aiAvatarUrl;
    const csrfToken = messageForm.dataset.csrfToken; // For Flask-WTF CSRF protection

    function getCurrentTimestamp() {
        const now = new Date();
        const hours = String(now.getHours()).padStart(2, '0');
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const day = String(now.getDate()).padStart(2, '0');
        const month = String(now.getMonth() + 1).padStart(2, '0'); // Month is 0-indexed
        return `${hours}:${minutes} ${day}/${month}`;
    }

    function scrollToBottom() {
        if (chatHistoryBody) {
            chatHistoryBody.scrollTop = chatHistoryBody.scrollHeight;
        }
    }

    function escapeHTML(str) {
        const p = document.createElement('p');
        p.appendChild(document.createTextNode(str));
        return p.innerHTML;
    }

    function appendMessage(text, sender, timestamp, avatarUrl) {
        const messageLi = document.createElement('li');
        messageLi.classList.add('chat-message');
        const displayTimestamp = timestamp || getCurrentTimestamp(); // Use provided timestamp or generate new

        let messageHtml = '';

        if (sender === 'user') {
            messageLi.classList.add('chat-message-right');
            messageHtml = `
                <div class="d-flex overflow-hidden">
                    <div class="chat-message-wrapper flex-grow-1">
                        <div class="chat-message-text">
                            <p class="mb-0">${escapeHTML(text)}</p>
                        </div>
                        <div class="text-end text-body-secondary mt-1">
                            <i class="icon-base ti tabler-checks icon-16px text-success me-1"></i>
                            <small>${displayTimestamp}</small>
                        </div>
                    </div>
                    <div class="user-avatar flex-shrink-0 ms-4">
                        <div class="avatar avatar-sm">
                            <img src="${avatarUrl || '/static/img/avatar.png'}" alt="User Avatar" class="rounded-circle" onerror="this.onerror=null; this.src='/static/img/avatar.png';"/>
                        </div>
                    </div>
                </div>`;
        } else { // AI sender
            messageLi.classList.add('chat-message-left'); // Ensure AI messages are consistently left
            messageHtml = `
                <div class="d-flex overflow-hidden">
                    <div class="user-avatar flex-shrink-0 me-4">
                        <div class="avatar avatar-sm">
                            <img src="${avatarUrl || '/static/img/ai_avatar.png'}" alt="AI Avatar" class="rounded-circle">
                        </div>
                    </div>
                    <div class="chat-message-wrapper flex-grow-1">
                        <div class="chat-message-text">
                            <p class="mb-0">${escapeHTML(text)}</p>
                        </div>
                        <div class="text-body-secondary mt-1">
                            <small>${displayTimestamp}</small>
                        </div>
                    </div>
                </div>`;
        }

        messageLi.innerHTML = messageHtml;
        
        if (chatHistoryList) {
            // Insert the new message before the thinking indicator if it's visible
            if (aiThinkingIndicator && aiThinkingIndicator.style.display !== 'none' && chatHistoryList.contains(aiThinkingIndicator)) {
                 chatHistoryList.insertBefore(messageLi, aiThinkingIndicator);
            } else {
                chatHistoryList.appendChild(messageLi);
            }
        }
        scrollToBottom();
    }

    if (messageForm) {
        messageForm.addEventListener('submit', async function (e) {
            e.preventDefault();
            const messageText = messageInput.value.trim();

            if (messageText && chatId) { // Changed from audioFileId to chatId
                // Append user's message immediately
                appendMessage(messageText, 'user', getCurrentTimestamp(), userAvatarUrl);
                messageInput.value = '';

                // Show AI thinking indicator
                if (aiThinkingIndicator) {
                    // Ensure the indicator is the last child or correctly positioned
                    if (chatHistoryList.lastChild !== aiThinkingIndicator) {
                        chatHistoryList.appendChild(aiThinkingIndicator);
                    }
                    aiThinkingIndicator.style.display = ''; 
                    scrollToBottom();
                }

                try {
                    const response = await fetch(`/api/chat/${chatId}/send_message`, { // Changed from audioFileId to chatId
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            ...(csrfToken && {'X-CSRFToken': csrfToken}) // Add CSRF token header if available
                        },
                        body: JSON.stringify({ message: messageText })
                    });

                    if (aiThinkingIndicator) {
                        aiThinkingIndicator.style.display = 'none';
                    }

                    if (response.ok) {
                        const data = await response.json();
                        // User message is already appended. Now append AI's message.
                        // The backend now returns both, but we only need to append the AI one here.
                        // Or, if we want to trust the server's timestamp for the user message, we could remove the client-side one and add both from server.
                        // For simplicity, we'll just add the AI message.
                        if (data.ai_message) {
                           appendMessage(data.ai_message.text, 'ai', data.ai_message.timestamp, aiAvatarUrl);
                        }
                    } else {
                        const errorData = await response.json();
                        console.error('Error sending message:', errorData.error || response.statusText);
                        appendMessage(`Error: ${errorData.error || 'Could not send message.'}`, 'ai', getCurrentTimestamp(), aiAvatarUrl); // Show error as AI message
                    }
                } catch (error) {
                    if (aiThinkingIndicator) {
                        aiThinkingIndicator.style.display = 'none';
                    }
                    console.error('Network error or other issue:', error);
                    appendMessage('Error: Could not connect to the server.', 'ai', getCurrentTimestamp(), aiAvatarUrl);
                }
            }
        });
    }

    // Initial scroll to bottom if there are existing messages
    scrollToBottom();
});
