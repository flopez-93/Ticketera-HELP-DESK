from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime
from sqlalchemy.exc import IntegrityError # Necesario para manejar posibles errores al crear usuarios

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///soporte.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ---------- MODELOS ----------
class User(db.Model):
    # CORRECCIÓN 1: Cambiado 'users' a 'usuarios' para coincidir con el esquema de tu DB
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(10), default='user')

class Ticket(db.Model):
    __tablename__ = 'tickets'
    id = db.Column(db.Integer, primary_key=True)
    # CORRECCIÓN 2: Cambiada la referencia de 'users.id' a 'usuarios.id'
    user_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(10), default='medium')
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('tickets', lazy=True))

# ---------- FUNCIONES DE INICIALIZACIÓN ----------
def create_initial_users():
    """Crea usuarios por defecto si la tabla está vacía."""
    try:
        if User.query.count() == 0:
            print("Creando usuarios iniciales...")
            # Credenciales para el login
            user_cliente = User(name='Ana Cliente', email='ana@cliente.com', password='user1234', role='user')
            user_analista = User(name='Juan Analista', email='juan@empresa.com', password='analyst1234', role='analyst')
            
            db.session.add_all([user_cliente, user_analista])
            db.session.commit()
            print("Usuarios iniciales creados exitosamente.")
        else:
            print("La tabla de usuarios ya contiene datos.")
    except IntegrityError:
        db.session.rollback()
        print("Error de integridad al crear usuarios, haciendo rollback.")
    except Exception as e:
        db.session.rollback()
        print(f"Ocurrió un error al inicializar usuarios: {e}")

# ---------- ENDPOINTS ----------

# CORRECCIÓN 3: Endpoint de ruta raíz para evitar el 404 al acceder a 127.0.0.1:5000
@app.route('/')
def home():
    return "Servidor de Soporte Técnico en funcionamiento. Usa soporte_frontend.html para interactuar."

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or 'email' not in data or 'password' not in data:
        return jsonify({"error": "Datos incompletos"}), 400

    # La consulta ya está corregida gracias al cambio en __tablename__ del modelo User
    user = User.query.filter_by(email=data['email'], password=data['password']).first()
    if not user:
        return jsonify({"error": "Email o contraseña incorrectos"}), 401

    return jsonify({
        "message": "Login exitoso",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    })

@app.route('/users', methods=['POST'])
def create_user():
    data = request.get_json()
    if not all(k in data for k in ('name', 'email', 'password', 'role')):
        return jsonify({"error": "Datos incompletos"}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "El email ya está registrado"}), 400

    new_user = User(
        name=data['name'],
        email=data['email'],
        password=data['password'],
        role=data['role']
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": "Usuario creado correctamente", "id": new_user.id}), 201

@app.route('/tickets', methods=['POST'])
def create_ticket():
    data = request.get_json()
    if not all(k in data for k in ('user_id', 'title', 'description')):
        return jsonify({"error": "Datos incompletos"}), 400

    new_ticket = Ticket(
        user_id=data['user_id'],
        title=data['title'],
        description=data['description'],
        priority=data.get('priority', 'medium'),
    )
    db.session.add(new_ticket)
    db.session.commit()
    return jsonify({"message": "Reclamo creado correctamente"}), 201

@app.route('/tickets', methods=['GET'])
def list_tickets():
    user_id = request.args.get('user_id')
    role = request.args.get('role')

    if role == 'analyst':
        tickets = Ticket.query.all()
    else:
        tickets = Ticket.query.filter_by(user_id=user_id).all()

    result = []
    for t in tickets:
        result.append({
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "priority": t.priority,
            "status": t.status,
            "created_at": t.created_at,
            "updated_at": t.updated_at,
            "user": {
                "id": t.user.id,
                "name": t.user.name,
                "email": t.user.email
            }
        })
    return jsonify(result)

@app.route('/tickets/<int:ticket_id>', methods=['PUT'])
def update_ticket(ticket_id):
    data = request.get_json()
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return jsonify({"error": "Ticket no encontrado"}), 404

    if 'status' in data:
        ticket.status = data['status']
    if 'priority' in data:
        ticket.priority = data['priority']

    db.session.commit()
    return jsonify({"message": "Ticket actualizado correctamente"})

# ---------- MAIN ----------
if __name__ == '__main__':
    with app.app_context():
        # Se crean las tablas con el esquema corregido
        db.create_all()
        # Se crean los usuarios iniciales para poder hacer login
        create_initial_users()
        
    app.run(debug=True)