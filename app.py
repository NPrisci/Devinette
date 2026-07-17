from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import random
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_ici_123456789'  # Changez ceci pour une vraie clé secrète

# Statistiques globales (en mémoire, perdues au redémarrage)
STATISTIQUES = {
    'parties_jouees': 0,
    'parties_gagnees': 0,
    'total_essais': 0,
    'meilleur_score': None,
    'historique': []
}

@app.route('/')
def index():
    """Page d'accueil avec choix de difficulté"""
    return render_template('index.html', stats=STATISTIQUES)

@app.route('/choisir_difficulte', methods=['POST'])
def choisir_difficulte():
    """Traite le choix de difficulté et initialise le jeu"""
    choix = request.form.get('difficulte')
    
    # Définir la plage en fonction du choix
    if choix == '1':
        maxi = 20
        difficulte_nom = "Facile"
    elif choix == '2':
        maxi = 50
        difficulte_nom = "Moyen"
    elif choix == '3':
        maxi = 100
        difficulte_nom = "Difficile"
    else:
        maxi = 20
        difficulte_nom = "Facile"
    
    # Initialiser la session
    session['maxi'] = maxi
    session['secret'] = random.randint(1, maxi)
    session['essais'] = 0
    session['propositions'] = []
    session['jeu_termine'] = False
    session['difficulte_nom'] = difficulte_nom
    session['difficulte_choix'] = choix
    
    STATISTIQUES['parties_jouees'] += 1
    
    return render_template('jeu.html', 
                          maxi=maxi, 
                          essais=0, 
                          propositions=[], 
                          message=f"🎮 Le jeu commence ! Devinez un nombre entre 1 et {maxi}.",
                          difficulte=difficulte_nom)

@app.route('/deviner', methods=['POST'])
def deviner():
    """Traite la proposition du joueur"""
    if session.get('jeu_termine', False):
        return redirect(url_for('index'))
    
    maxi = session.get('maxi', 20)
    secret = session.get('secret', random.randint(1, 20))
    
    try:
        proposition = int(request.form.get('proposition'))
    except (ValueError, TypeError):
        return render_template('jeu.html', 
                              maxi=maxi, 
                              essais=session.get('essais', 0), 
                              propositions=session.get('propositions', []),
                              message="❌ Veuillez entrer un nombre valide.", 
                              erreur=True,
                              difficulte=session.get('difficulte_nom', 'Facile'))
    
    # Vérifier que la proposition est dans les limites
    if proposition < 1 or proposition > maxi:
        return render_template('jeu.html', 
                              maxi=maxi, 
                              essais=session.get('essais', 0), 
                              propositions=session.get('propositions', []),
                              message=f"⚠️ Veuillez entrer un nombre entre 1 et {maxi}.", 
                              erreur=True,
                              difficulte=session.get('difficulte_nom', 'Facile'))
    
    # Ajouter la proposition
    propositions = session.get('propositions', [])
    propositions.append(proposition)
    session['propositions'] = propositions
    essais = session.get('essais', 0) + 1
    session['essais'] = essais
    
    # Vérifier la proposition
    if proposition < secret:
        if secret - proposition > 10:
            message = "📉 Trop petit ! ❄️"
            emoji = "❄️"
        else:
            message = "📏 Petit, mais tu t'approches !"
            emoji = "🔄"
        
        return render_template('jeu.html', 
                              maxi=maxi, 
                              essais=essais, 
                              propositions=propositions,
                              message=message, 
                              erreur=False,
                              difficulte=session.get('difficulte_nom', 'Facile'),
                              derniere_proposition=proposition,
                              emoji=emoji)
    
    elif proposition > secret:
        if proposition - secret > 10:
            message = "📈 Trop grand ! 🔥"
            emoji = "🔥"
        else:
            message = "📏 Grand, mais tu t'approches !"
            emoji = "🔄"
        
        return render_template('jeu.html', 
                              maxi=maxi, 
                              essais=essais, 
                              propositions=propositions,
                              message=message, 
                              erreur=False,
                              difficulte=session.get('difficulte_nom', 'Facile'),
                              derniere_proposition=proposition,
                              emoji=emoji)
    
    else:
        # Le joueur a trouvé !
        session['jeu_termine'] = True
        
        # Mettre à jour les statistiques
        STATISTIQUES['parties_gagnees'] += 1
        STATISTIQUES['total_essais'] += essais
        
        if STATISTIQUES['meilleur_score'] is None or essais < STATISTIQUES['meilleur_score']:
            STATISTIQUES['meilleur_score'] = essais
        
        # Ajouter à l'historique
        STATISTIQUES['historique'].append({
            'date': datetime.now().strftime('%d/%m/%Y %H:%M'),
            'difficulte': session.get('difficulte_nom', 'Facile'),
            'essais': essais,
            'maxi': maxi,
            'nombre': secret
        })
        # Garder seulement les 10 derniers
        if len(STATISTIQUES['historique']) > 10:
            STATISTIQUES['historique'] = STATISTIQUES['historique'][-10:]
        
        return render_template('victoire.html', 
                              essais=essais, 
                              propositions=propositions,
                              secret=secret, 
                              maxi=maxi,
                              difficulte=session.get('difficulte_nom', 'Facile'),
                              stats=STATISTIQUES)

@app.route('/rejouer', methods=['POST'])
def rejouer():
    """Redirige vers le choix de difficulté pour une nouvelle partie"""
    return redirect(url_for('index'))

@app.route('/abandonner', methods=['POST'])
def abandonner():
    """Permet d'abandonner la partie et de voir la solution"""
    secret = session.get('secret', '?')
    maxi = session.get('maxi', 20)
    essais = session.get('essais', 0)
    propositions = session.get('propositions', [])
    
    session['jeu_termine'] = True
    
    return render_template('abandon.html', 
                          secret=secret, 
                          maxi=maxi, 
                          essais=essais, 
                          propositions=propositions,
                          difficulte=session.get('difficulte_nom', 'Facile'))

@app.route('/statistiques')
def statistiques():
    """Affiche les statistiques détaillées"""
    return render_template('statistiques.html', stats=STATISTIQUES)

@app.route('/reset_stats', methods=['POST'])
def reset_stats():
    """Réinitialise les statistiques"""
    STATISTIQUES['parties_jouees'] = 0
    STATISTIQUES['parties_gagnees'] = 0
    STATISTIQUES['total_essais'] = 0
    STATISTIQUES['meilleur_score'] = None
    STATISTIQUES['historique'] = []
    return redirect(url_for('statistiques'))

if __name__ == '__main__':
    app.run(debug=True)