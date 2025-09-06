from odoo import http
import xmlrpc.client
import jwt
from odoo.http import request
from datetime import datetime, timedelta
import json

class OrderSummaryController(http.Controller):

    @http.route('/api/v1/login', type='json', auth='public', methods=['POST'], csrf=False)
    def login(self, **kwargs):
        """Generate JWT Token for a user"""
        data = json.loads(request.httprequest.data.decode('utf-8'))
        username = data.get('username')
        password = data.get('password')
        db = data.get('db')
        common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format('http://localhost:8018/'))

        user = common.authenticate(db, username, password, {})
        # Find the user in the system

        # Check if user exists and the password is correct
        if user:
            # Generate a JWT token
            token = self._generate_jwt_token(user)
            return {'status': 'success', 'token': token}

        # If credentials are wrong, raise an error
        return {'status': 'error', 'message': 'Invalid credentials'}

    def _generate_jwt_token(self, user_id):
        """Generate a JWT token for the user"""
        # Secret key to sign the JWT token
        SECRET_KEY = 'your-secret-key'  # Replace with your actual secret key

        # Token expiration time (1 hour)
        expiration = datetime.utcnow() + timedelta(minutes=1)

        # Payload containing user_id and expiration time
        payload = {
            'user_id': user_id,
            'exp': expiration
        }

        # Encode the payload and generate the token
        token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')
        return token

    @http.route('/api/v1/order-summary', type='http', auth='user', methods=['GET'], csrf=False)
    def order_summary(self, **kwargs):
        try:
            delivery_ids = kwargs.get('delivery_ids')
            product_templates = kwargs.get('product_templates')

            # Convert JSON-style string inputs to actual lists
            if delivery_ids:
                delivery_ids = json.loads(delivery_ids)
            else:
                delivery_ids = []

            if product_templates:
                product_templates = json.loads(product_templates)
            else:
                product_templates = []

            # Build the domain
            domain = []
            if delivery_ids:
                domain.append(('id', 'in', delivery_ids))
            if product_templates:
                domain.append(('move_line_ids.product_id.product_tmpl_id.name', 'in', product_templates))

            # Fetch stock.picking records (Deliveries)
            pickings = request.env['stock.picking'].sudo().search(domain)

            # Prepare response data
            result = []
            for picking in pickings:
                for move in picking.move_line_ids:
                    result.append({
                        'picking_id': picking.id,
                        'picking_name': picking.name,
                        'product_id': move.product_id.id,
                        'product_name': move.product_id.name,
                        'product_template': move.product_id.product_tmpl_id.name,
                        'quantity_done': move.quantity
                    })

            return request.make_response(
                json.dumps({'status': 'success', 'data': result}),
                headers=[('Content-Type', 'application/json')]
            )

        except Exception as e:
            return request.make_response(
                json.dumps({'status': 'error', 'message': str(e)}),
                headers=[('Content-Type', 'application/json')],
                status=500
            )
