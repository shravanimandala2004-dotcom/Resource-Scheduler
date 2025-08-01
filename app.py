

from flask import Flask, render_template, request, redirect, url_for, session
from flask import Flask, render_template
from datetime import datetime, timedelta
import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',       # e.g., 'root'
        password='Shravani@1234',   # e.g., 'admin123'
        database='ap_reservation'         # the DB you created
    )

app = Flask(__name__)
app.secret_key = 'your-secret-key'

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password, role) VALUES ( %s, %s, %s)",
                           ( username, password, role))
            conn.commit()
            conn.close()
            return redirect(url_for('index'))
        except Exception as e:
            return f"Signup failed: {str(e)}"
    
    return render_template('signup.html')


@app.route('/user')
def user_dashboard():
    return render_template('user_dashboard.html')

@app.route('/admin')
def admin_dashboard():
    return render_template('admin_dashboard.html')



@app.route('/reserve', methods=['GET', 'POST'])
def reserve():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        resource_id = request.form['resource_id']
        start_dt = datetime.strptime(request.form['start_datetime'], '%Y-%m-%dT%H:%M')
        end_dt = datetime.strptime(request.form['end_datetime'], '%Y-%m-%dT%H:%M')

        duration = end_dt - start_dt

        if duration <= timedelta(0):
            conn.close()
            return "⛔ End time must be after start time"
        elif duration > timedelta(days=15):
            conn.close()
            return "⛔ Reservation cannot be longer than 15 days"

        # Check active reservations
        cursor.execute("""
    SELECT r.id, r.resource_id, r.start_datetime, r.end_datetime,
           res.name AS resource_name, res.link
    FROM reservations r
    JOIN resources res ON r.resource_id = res.id
    WHERE r.user_id = %s AND r.end_datetime >= NOW()
""", (user_id,))
        active_reservations = cursor.fetchall()

        if len(active_reservations) >= 2:
            conn.close()
            return "⚠️ You already have 2 active reservations."

        cursor.execute("""
            INSERT INTO reservations (user_id, resource_id, start_datetime, end_datetime)
            VALUES (%s, %s, %s, %s)
        """, (user_id, resource_id, start_dt, end_dt))
        conn.commit()
        conn.close()
        return redirect(url_for('reserve'))

    # GET method: Fetch inventory and user's active reservations
    cursor.execute("SELECT * FROM resources")
    resources = cursor.fetchall()

    cursor.execute("""
        SELECT * FROM reservations 
        WHERE user_id = %s AND end_datetime >= NOW()
    """, (user_id,))
    active_reservations = cursor.fetchall()

    conn.close()

    return render_template('reserve.html', resources=resources, active_reservations=active_reservations, active_count=len(active_reservations))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')

        if not username or not password or not role:
            return "Missing username, password, or role."

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s AND role=%s",
                       (username, password, role))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']     
            session['username'] = username
            session['role'] = role
            return redirect(url_for('inventory'))
        else:
            return "❌ Invalid login credentials"
    else:
        return redirect(url_for('index'))




@app.route('/inventory', methods=['GET', 'POST'])
def inventory():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Handle add resource (admin only)
    if request.method == 'POST' and session.get('role') == 'admin':
        name = request.form['resource_name']
        ap_count = request.form['ap_count']
        status = request.form['status']
        link = request.form['link']
        cursor.execute("INSERT INTO resources (name, ap_count, status, link) VALUES (%s, %s, %s, %s)",
                       (name, ap_count, status, link))
        conn.commit()

    # Fetch resources
    cursor.execute("SELECT * FROM resources")
    resources = cursor.fetchall()
    conn.close()
    return render_template('inventory.html', resources=resources, role=session.get('role'))

@app.route('/delete_resource/<int:id>')
def delete_resource(id):
    if session.get('role') == 'admin':
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM resources WHERE id = %s", (id,))
        conn.commit()
        conn.close()
    return redirect(url_for('inventory'))





if __name__ == '__main__':
    app.run(debug=True)

