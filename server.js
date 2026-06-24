require('dotenv').config();
const express = require('express');
const cors = require('cors');

const app = express();
app.use(cors());

// On garde la fausse route d'authentification pour la forme (et pour ton UI)
app.get('/auth', (req, res) => {
    res.redirect('http://localhost:3000/callback?code=fake_auth_code_123');
});

app.get('/callback', (req, res) => {
    res.send(`
        <h2>Authentification Simulée réussie !</h2>
        <p>Tu peux fermer cette page.</p>
        <script>
            localStorage.setItem('strava_token', 'fake_token_pour_le_dev');
            setTimeout(() => window.close(), 1500);
        </script>
    `);
});

// La route PMC qui génère de fausses données Strava
app.get('/athlete/pmc', (req, res) => {
    try {
        // 1. GÉNÉRATION DU "MOCK" STRAVA
        // On crée un faux historique d'activités sur 90 jours
        const mockStravaActivities = [];
        const today = new Date();
        
        for (let i = 90; i >= 0; i--) {
            const d = new Date(today);
            d.setDate(d.getDate() - i);
            
            // On simule que tu as roulé environ 4 jours sur 7
            if (Math.random() > 0.4) {
                mockStravaActivities.push({
                    name: "Sortie simulée",
                    start_date_local: d.toISOString(),
                    moving_time: Math.floor(Math.random() * 3600) + 3600, // entre 1h et 2h
                    suffer_score: Math.floor(Math.random() * 80) + 30 // Faux TSS entre 30 et 110
                });
            }
        }

        // 2. AGRÉGATION COMME DANS LE VRAI CODE
        const dailyTSS = {};
        mockStravaActivities.forEach(act => {
            const date = act.start_date_local.split('T')[0];
            const tss = act.suffer_score; 
            dailyTSS[date] = (dailyTSS[date] || 0) + tss;
        });

        // 3. MOTEUR DE CALCUL PMC (Lissage de Banister)
        let ctl = 40; // On part avec une base de forme pour que la courbe soit jolie
        let atl = 40;
        const pmcData = [];

        for (let i = 90; i >= 0; i--) {
            const d = new Date(today);
            d.setDate(d.getDate() - i);
            const dateStr = d.toISOString().split('T')[0];
            
            const todayTSS = dailyTSS[dateStr] || 0;
            const tsb = ctl - atl;
            
            ctl = ctl + (todayTSS - ctl) / 42;
            atl = atl + (todayTSS - atl) / 7;

            pmcData.push({
                date: d.toLocaleDateString('fr', {month: 'short', day: 'numeric'}),
                tss: todayTSS,
                ctl: Math.round(ctl * 10) / 10,
                atl: Math.round(atl * 10) / 10,
                tsb: Math.round(tsb * 10) / 10
            });
        }

        res.json({
            current: pmcData[pmcData.length - 1],
            history: pmcData
        });

    } catch (error) {
        console.error('Erreur:', error.message);
        res.status(500).json({ error: "Erreur lors du calcul PMC" });
    }
});

const PORT = 3000;
app.listen(PORT, () => console.log(`Serveur de dev (Mode MOCK) actif sur le port ${PORT} 🚴‍♂️`));