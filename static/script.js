document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('userForm');
    
    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const name = document.getElementById('name').value;
            const email = document.getElementById('email').value;
            
            if (name && email) {
                try {
                    const response = await fetch('/set_user', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({ name: name, email: email }),
                    });
                    
                    if (response.ok) {
                        window.location.href = '/detect';
                    } else {
                        alert('Error saving details. Please try again.');
                    }
                } catch (error) {
                    console.error('Error:', error);
                    alert('Connection error.');
                }
            }
        });
    }
});
