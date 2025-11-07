const chatHistory = document.getElementById("chat-history");
const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const newChatBtn = document.querySelector(".new-chat");
const sidebar = document.querySelector(".sidebar");

let chats = [{ title: "Civilization Chat 1", messages: [] }];
let currentChatIdx = 0;
let activeSpeakBtn = null;

// --- 1. تحميل الأصوات بذكاء ---
let availableVoices = [];

function loadVoices() {
  availableVoices = window.speechSynthesis.getVoices();
  console.log(`تم تحميل ${availableVoices.length} صوت.`);
  
  // طباعة الأصوات العربية للمراجعة (في الـ Console)
  const arVoices = availableVoices.filter(v => v.lang.includes('ar'));
  if (arVoices.length > 0) {
      console.log("✅ تم العثور على أصوات عربية:", arVoices.map(v => v.name));
  } else {
      console.warn("⚠️ لم يتم العثور على أصوات عربية حتى الآن. تأكد من إعادة تشغيل الجهاز.");
  }
}

// محاولة التحميل فوراً وعند تغير الأصوات
loadVoices();
if (speechSynthesis.onvoiceschanged !== undefined) {
  speechSynthesis.onvoiceschanged = loadVoices;
}

// --- VOICE FUNCTIONALITY ---
function speakText(text, btnElement) {
  // إيقاف الصوت إذا ضغطنا نفس الزر
  if (activeSpeakBtn === btnElement && window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    resetButton(btnElement);
    activeSpeakBtn = null;
    return;
  }

  // إيقاف أي صوت سابق
  window.speechSynthesis.cancel();
  if (activeSpeakBtn) resetButton(activeSpeakBtn);

  const utterance = new SpeechSynthesisUtterance(text);
  
  // --- كشف اللغة واختيار الصوت المصري ---
  const arabicPattern = /[\u0600-\u06FF]/;
  const isArabic = arabicPattern.test(text);

  if (isArabic) {
      // 1. نحاول البحث عن صوت مصري تحديداً
      let arabicVoice = availableVoices.find(voice => voice.lang.includes('ar-EG'));
      
      // 2. لو مفيش مصري، نجيب أي صوت عربي وخلاص
      if (!arabicVoice) {
          arabicVoice = availableVoices.find(voice => voice.lang.includes('ar'));
      }

      if (arabicVoice) {
          utterance.voice = arabicVoice;
          utterance.lang = arabicVoice.lang;
          console.log("يتم التحدث بصوت:", arabicVoice.name);
      } else {
          console.warn("لم يتم العثور على صوت عربي، سيتم استخدام الافتراضي.");
          utterance.lang = 'ar-SA'; // محاولة أخيرة
      }
  } else {
      utterance.lang = 'en-US';
      const englishVoice = availableVoices.find(voice => voice.lang.includes('en-US') || voice.lang.includes('en-GB'));
      if (englishVoice) utterance.voice = englishVoice;
  }

  utterance.rate = 1; 
  utterance.pitch = 1; 

  // تحديث شكل الزر
  if (btnElement) {
    btnElement.innerHTML = "⏹️"; 
    btnElement.classList.add("speaking"); 
    btnElement.title = "اضغط للإسكات";
    activeSpeakBtn = btnElement;
  }

  utterance.onend = () => {
    if (activeSpeakBtn === btnElement) {
        resetButton(btnElement);
        activeSpeakBtn = null;
    }
  };

  utterance.onerror = (e) => {
    console.error("خطأ في الصوت:", e);
    if (activeSpeakBtn === btnElement) {
        resetButton(btnElement);
        activeSpeakBtn = null;
    }
  };

  window.speechSynthesis.speak(utterance);
}

function resetButton(btn) {
    if (!btn) return;
    btn.innerHTML = "🔊";
    btn.classList.remove("speaking");
    btn.title = "استمع";
}

// --- باقي كود الواجهة ---

function renderChatList() {
  let chatList = document.getElementById("chat-list");
  if (!chatList) {
    chatList = document.createElement("div");
    chatList.id = "chat-list";
    sidebar.appendChild(chatList);
  }
  
  chatList.innerHTML = "";
  
  chats.forEach((chat, idx) => {
    let title = chat.messages.length > 0
      ? chat.messages[0].content
      : `Conversation ${idx + 1}`;
      
    if (title.length > 25) title = title.slice(0, 25) + "...";
    
    const btn = document.createElement("button");
    btn.innerHTML = `<span class="chat-icon">📜</span> ${title}`;
    btn.className = "chat-list-btn" + (idx === currentChatIdx ? " active" : "");
    btn.onclick = () => switchChat(idx);
    chatList.appendChild(btn);
  });
}

function loadChatHistory() {
  chatHistory.innerHTML = "";
  window.speechSynthesis.cancel();
  activeSpeakBtn = null;
  
  if (chats[currentChatIdx].messages.length === 0) {
    addMessage("Welcome to the Ancient Egypt Archive. Ask me anything about the civilization.", "system", false);
    return;
  }

  chats[currentChatIdx].messages.forEach((msg) =>
    addMessage(msg.content, msg.role, false)
  );
}

function addMessage(content, role, save = true) {
  const msg = document.createElement("div");
  
  if (role === "system") {
    msg.className = "message system";
    msg.textContent = content;
  } else {
    msg.className = "message " + (role === "user" ? "user" : "bot");
    
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.innerHTML = role === "user" ? "👤" : "👁️"; 
    msg.appendChild(avatar);

    const text = document.createElement("div");
    text.className = "text-content";
    text.textContent = content;
    if (/[\u0600-\u06FF]/.test(content)) {
        text.style.direction = "rtl";
        text.style.textAlign = "right";
    }
    msg.appendChild(text);

    if (content !== "Thinking...") {
        const speakBtn = document.createElement("button");
        speakBtn.className = "speak-btn";
        speakBtn.innerHTML = "🔊"; 
        speakBtn.title = "استمع";
        speakBtn.onclick = function() { speakText(content, this); };
        msg.appendChild(speakBtn);
    }
  }

  chatHistory.appendChild(msg);
  chatHistory.scrollTop = chatHistory.scrollHeight;

  if (save && role !== "system") {
    chats[currentChatIdx].messages.push({ content, role });
    if (chats[currentChatIdx].messages.length === 1) {
      renderChatList();
    }
  }
}

function switchChat(idx) {
  currentChatIdx = idx;
  renderChatList();
  loadChatHistory();
}

newChatBtn.addEventListener("click", () => {
  const newChat = { title: `Conversation ${chats.length + 1}`, messages: [] };
  chats.push(newChat);
  currentChatIdx = chats.length - 1;
  renderChatList();
  loadChatHistory();
  userInput.focus();
});

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = userInput.value.trim();
  if (!message) return;

  addMessage(message, "user");
  userInput.value = "";

  const loadingId = "loading-" + Date.now();
  addMessage("Thinking...", "bot", false);
  const loadingMsg = chatHistory.lastChild;
  loadingMsg.id = loadingId;

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();

    chatHistory.removeChild(document.getElementById(loadingId));
    
    addMessage(data.response, "bot");
    
    const lastMsg = chatHistory.lastChild;
    const btn = lastMsg.querySelector(".speak-btn");
    if (btn) {
        // تأخير بسيط لضمان تحميل الأصوات بعد إعادة التشغيل
        setTimeout(() => speakText(data.response, btn), 500);
    }
    
  } catch (err) {
    if(document.getElementById(loadingId)) {
        chatHistory.removeChild(document.getElementById(loadingId));
    }
    addMessage("Connection to the archive lost. Please try again.", "system", false);
    console.error(err);
  }
});

window.addEventListener("DOMContentLoaded", () => {
  renderChatList();
  loadChatHistory();
});