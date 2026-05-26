// Efek energi saat hover tombol
document.addEventListener('DOMContentLoaded', function() {
    const buttons = document.querySelectorAll('.btn');
    
    buttons.forEach(button => {
        button.addEventListener('mouseenter', function() {
            // Tentukan warna berdasarkan kelas tombol
            let color = '#0066cc'; // default biru
            if (this.classList.contains('btn-danger')) color = '#cc0000';
            if (this.classList.contains('btn-success')) color = '#00cc66';
            if (this.classList.contains('btn-warning')) color = '#ffcc00';
            
            // Buat elemen energi
            const energy = document.createElement('div');
            energy.style.position = 'absolute';
            energy.style.width = '0';
            energy.style.height = '0';
            energy.style.borderRadius = '50%';
            energy.style.background = `radial-gradient(circle, ${color}33, transparent)`;
            energy.style.top = '50%';
            energy.style.left = '50%';
            energy.style.transform = 'translate(-50%, -50%)';
            energy.style.transition = 'all 0.6s ease';
            
            this.style.position = 'relative';
            this.appendChild(energy);
            
            // Animasi energi
            setTimeout(() => {
                energy.style.width = '200px';
                energy.style.height = '200px';
                energy.style.opacity = '0';
            }, 10);
            
            // Hapus setelah animasi selesai
            setTimeout(() => {
                energy.remove();
            }, 700);
        });
    });
    
    // Efek partikel pada kartu hover
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.boxShadow = `0 0 20px rgba(0, 102, 204, 0.3)`;
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.1)';
        });
    });
});