const BACKEND = 'http://localhost:8000';

const messagesDiv = document.getElementById('messages');
const questionInput = document.getElementById('question-input');
const welcomeDiv = document.getElementById('welcome');
const docList = document.getElementById('doc-list');

let currentChatId = null;
let currentUser = null;            // NEW - stores logged in username


// ---- LOGIN ----
async function login() {
    var username = document.getElementById('username').value.trim();
    var password = document.getElementById('password').value.trim();

    if (!username || !password) {
        document.getElementById('login-error').innerText = 'Please enter username and password';
        return;
    }

    try {
        var res = await fetch(BACKEND + '/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        var data = await res.json();

        if (data.success) {
            currentUser = data.username;
            document.getElementById('login-screen').style.display = 'none';
            document.getElementById('chat-screen').style.display = 'flex';
            document.getElementById('logged-in-user').innerText = '👤 ' + currentUser;
            await startNewChat();
            await loadSidebar();
        } else {
            document.getElementById('login-error').innerText = data.error;
        }
    } catch (err) {
        document.getElementById('login-error').innerText = 'Cannot reach backend. Is Flask running?';
    }
}


// ---- SIGNUP ----
// DELETED THE SIGNUP FUNCTION


// ---- LOGOUT ----
function logout() {
    currentUser = null;
    currentChatId = null;
    document.getElementById('chat-screen').style.display = 'none';
    document.getElementById('login-screen').style.display = 'flex';
    document.getElementById('username').value = '';
    document.getElementById('password').value = '';
    document.getElementById('login-error').innerText = '';
}


// ---- START NEW CHAT ----
async function startNewChat() {
    try {
        var res = await fetch(BACKEND + '/new_chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: currentUser })   // send username
        });
        var data = await res.json();
        currentChatId = data.chat_id;
    } catch (err) {
        console.log('Could not create new chat:', err);
    }

    messagesDiv.innerHTML = '';
    messagesDiv.appendChild(welcomeDiv);
    welcomeDiv.style.display = 'flex';
    questionInput.value = '';
}


// ---- LOAD SIDEBAR ----
async function loadSidebar() {
    try {
        var res = await fetch(BACKEND + '/get_history', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: currentUser })   // send username
        });
        var history = await res.json();
        var chatIds = Object.keys(history).reverse();

        if (chatIds.length === 0) {
            docList.innerHTML = '<p class="muted">No previous chats.</p>';
            return;
        }

        docList.innerHTML = '';
        chatIds.forEach(function(chatId) {
            var chat = history[chatId];
            if (chat.messages.length === 0) return;

            var item = document.createElement('div');
            item.className = 'chat-item';

            var title = document.createElement('span');
            title.innerText = chat.title;
            title.onclick = function() { loadChat(chatId); };

            var deleteBtn = document.createElement('button');
            deleteBtn.innerText = '×';
            deleteBtn.className = 'delete-btn';
            deleteBtn.onclick = async function(e) {
                e.stopPropagation();
                await deleteChat(chatId);
            };

            item.appendChild(title);
            item.appendChild(deleteBtn);
            docList.appendChild(item);
        });

    } catch (err) {
        console.log('Could not load history:', err);
    }
}


// ---- LOAD OLD CHAT ----
async function loadChat(chatId) {
    try {
        var res = await fetch(BACKEND + '/get_chat/' + chatId, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: currentUser })   // send username
        });
        var chat = await res.json();
        currentChatId = chatId;
        messagesDiv.innerHTML = '';
        chat.messages.forEach(function(msg) {
            addBubble(msg.role, msg.text);
        });
    } catch (err) {
        console.log('Could not load chat:', err);
    }
}


// ---- DELETE CHAT ----
async function deleteChat(chatId) {
    try {
        await fetch(BACKEND + '/delete_chat/' + chatId, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: currentUser })   // send username
        });
        if (chatId === currentChatId) {
            await startNewChat();
        }
        await loadSidebar();
    } catch (err) {
        console.log('Could not delete chat:', err);
    }
}


// ---- SEND MESSAGE ----
async function sendMessage() {
    var question = questionInput.value.trim();
    if (!question) return;

    if (welcomeDiv) welcomeDiv.style.display = 'none';
    addBubble('user', question);
    questionInput.value = '';
    questionInput.style.height = '44px';
    showTyping();

    try {
        var res = await fetch(BACKEND + '/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: question,
                chat_id: currentChatId,
                username: currentUser             // send username
            })
        });
        var data = await res.json();
        removeTyping();
        addBubble('assistant', data.answer, data.sources);
    } catch (err) {
        removeTyping();
        addBubble('assistant', 'Error: Could not reach backend. Is Flask running?');
    }
}


// ---- ADD BUBBLE ----
function addBubble(role, text, sources) {
    var row = document.createElement('div');
    row.className = 'msg-row ' + role;
    var bubble = document.createElement('div');
    bubble.className = 'bubble ' + role;
    bubble.innerText = text;

    if (sources && sources.length > 0) {
        var sourcesDiv = document.createElement('div');
        sourcesDiv.className = 'sources';
        sourcesDiv.innerHTML = 'Sources: ';
        var seen = [];
        sources.forEach(function(s) {
            if (seen.indexOf(s.source) === -1) {
                seen.push(s.source);
                var pill = document.createElement('span');
                pill.className = 'source-pill';
                pill.innerText = s.source;
                sourcesDiv.appendChild(pill);
            }
        });
        bubble.appendChild(sourcesDiv);
    }

    row.appendChild(bubble);
    messagesDiv.appendChild(row);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}


// ---- TYPING ----
function showTyping() {
    var row = document.createElement('div');
    row.className = 'msg-row assistant';
    row.id = 'typing-row';
    row.innerHTML = '<div class="bubble assistant"><div class="typing"><span></span><span></span><span></span></div></div>';
    messagesDiv.appendChild(row);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeTyping() {
    var row = document.getElementById('typing-row');
    if (row) row.remove();
}


// ---- NEW CHAT BUTTON ----
async function newChat() {
    currentChatId = null;
    await startNewChat();
    await loadSidebar();
}


// ---- ENTER KEY ----
questionInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

questionInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = this.scrollHeight + 'px';
});