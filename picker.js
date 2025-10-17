// picker.js

async function postForm(url, formObj) {
  const fd = new FormData();
  for (const k in formObj) fd.append(k, formObj[k]);
  const res = await fetch(url, { method: 'POST', body: fd });
  return res;
}

document.getElementById('mark').addEventListener('click', async () => {
  const picker_id = document.getElementById('picker_id').value.trim();
  const ticket = document.getElementById('ticket').value.trim();
  const statusDiv = document.getElementById('message_box');
  
  if (!picker_id) { showMessage('Enter picker ID', true); return; }
  if (!ticket) { showMessage('Enter or scan ticket number', true); return; }

  try {
    const res = await postForm('/api/pick/', { picker_id, ticket_number: ticket });
    if (!res.ok) {
      const txt = await res.text();
      showMessage('Error: ' + txt, true);
      return;
    }
    const j = await res.json();
    showMessage(`✅ Picked at: ${j.picked_at}`, false);

    document.getElementById('ticket').value = '';
    document.getElementById('ticket').focus();
  } catch (err) {
    showMessage('Network error: ' + err, true);
  }
});

// allow Enter key to submit
document.getElementById('ticket').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    document.getElementById('mark').click();
  }
});

function showMessage(msg, isError) {
  const box = document.getElementById('message_box');
  box.innerText = msg;
  box.style.color = isError ? 'red' : 'green';
}
