# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Sruthi Pavithran (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
import json
import logging
import xmlrpc.client

from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)


class RestApi(http.Controller):
    """This is a controller which is used to generate responses based on the
    API requests"""

    def auth_api_key(self, api_key):
        """This function is used to authenticate the API key when sending a
        request"""
        user_id = request.env['res.users'].sudo().search([('api_key', '=', api_key)])
        if api_key is not None and user_id:
            response = True
        elif not user_id:
            response = ('<html><body><h2>Invalid <i>API Key</i> '
                        '!</h2></body></html>')
        else:
            response = ("<html><body><h2>No <i>API Key</i> Provided "
                        "!</h2></body></html>")
        return response

    def generate_response(self, method, model, rec_id, filters=None):
        """This function is used to generate the response based on the type
        of request and the parameters given"""
        option = request.env['connection.api'].search(
            [('model_id', '=', model)], limit=1)
        model_name = option.model_id.model
        if method != 'DELETE':
            data = json.loads(request.httprequest.data)
        else:
            data = {}
        fields = []
        if data:
            for field in data['fields']:
                fields.append(field)
        if not fields and method != 'DELETE':
            return ("<html><body><h2>No fields selected for the model"
                    "</h2></body></html>")
        if not option:
            return ("<html><body><h2>No Record Created for the model"
                    "</h2></body></html>")
        try:
            if method == 'GET':
                print('hello')
                if not option.is_get:
                    return ("<html><body><h2>Method Not Allowed"
                            "</h2></body></html>")
                else:
                    datas = []
                    domain = []
                    if rec_id != 0:
                        domain = [('id', '=', rec_id)]
                    if filters:
                        for key, value in filters.items():
                            domain.append((key, '=', value))

                    partner_records = request.env[
                        str(model_name)].search_read(
                        domain=domain,
                        fields=fields
                    )
                    data = json.dumps({
                        'records': partner_records
                    })
                    datas.append(data)
                    return request.make_response(data=datas)
        except Exception as e:
            _logger.error("Error in generate_response: %s", e)
            return ("<html><body><h2>Invalid JSON Data"
                    "</h2></body></html>")
        if method == 'POST':
            if not option.is_post:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                try:
                    data = json.loads(request.httprequest.data)
                    datas = []
                    new_resource = request.env[str(model_name)].create(
                        data['values'])
                    partner_records = request.env[
                        str(model_name)].search_read(
                        domain=[('id', '=', new_resource.id)],
                        fields=fields
                    )
                    new_data = json.dumps({'New resource': partner_records, })
                    datas.append(new_data)
                    return request.make_response(data=datas)
                except Exception as e:
                    _logger.error("Error in generate_response: %s", e)
                    return ("<html><body><h2>Invalid JSON Data"
                            "</h2></body></html>")
        if method == 'PUT':
            if not option.is_put:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                if rec_id == 0:
                    return ("<html><body><h2>No ID Provided"
                            "</h2></body></html>")
                else:
                    resource = request.env[str(model_name)].browse(
                        int(rec_id))
                    if not resource.exists():
                        return ("<html><body><h2>Resource not found"
                                "</h2></body></html>")
                    else:
                        try:
                            datas = []
                            data = json.loads(request.httprequest.data)
                            resource.write(data['values'])
                            partner_records = request.env[
                                str(model_name)].search_read(
                                domain=[('id', '=', resource.id)],
                                fields=fields
                            )
                            new_data = json.dumps(
                                {'Updated resource': partner_records,
                                 })
                            datas.append(new_data)
                            return request.make_response(data=datas)

                        except Exception as e:
                            _logger.error("Error in generate_response: %s", e)
                            return ("<html><body><h2>Invalid JSON Data "
                                    "!</h2></body></html>")
        if method == 'DELETE':
            if not option.is_delete:
                return ("<html><body><h2>Method Not Allowed"
                        "</h2></body></html>")
            else:
                if rec_id == 0:
                    return ("<html><body><h2>No ID Provided"
                            "</h2></body></html>")
                else:
                    resource = request.env[str(model_name)].browse(
                        int(rec_id))
                    if not resource.exists():
                        return ("<html><body><h2>Resource not found"
                                "</h2></body></html>")
                    else:

                        records = request.env[
                            str(model_name)].search_read(
                            domain=[('id', '=', resource.id)],
                            fields=['id', 'display_name']
                        )
                        remove = json.dumps(
                            {"Resource deleted": records,
                             })
                        resource.unlink()
                        return request.make_response(data=remove)

    @http.route(['/send_request'], type='http',
                auth='none',
                methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def fetch_data(self, **kw):
        """This controller will be called when sending a request to the
        specified URL, and it will authenticate the API key and then will
        generate the result"""
        http_method = request.httprequest.method
        api_key = request.httprequest.headers.get('api-key')
        auth_api = self.auth_api_key(api_key)
        model = kw.get('model')
        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        request.session.authenticate(request.session.db, username,
                                     password)
        model_id = request.env['ir.model'].search(
            [('model', '=', model)])
        if not model_id:
            return ("<html><body><h3>Invalid model, check spelling or maybe "
                    "the related "
                    "module is not installed"
                    "</h3></body></html>")

        if auth_api == True:
            if not kw.get('Id'):
                rec_id = 0
            else:
                rec_id = int(kw.get('Id'))

            filters = {key: value for key, value in kw.items() if key not in ['model', 'Id']}
            result = self.generate_response(http_method, model_id.id, rec_id, filters)
            return result
        else:
            return auth_api

    @http.route(['/odoo_connect'], type="http", auth="none", csrf=False,
                methods=['GET'])
    def odoo_connect(self, **kw):
        """This is the controller which initializes the API transaction by
        generating the API key for a specific user and database"""

        username = request.httprequest.headers.get('login')
        password = request.httprequest.headers.get('password')
        db = request.httprequest.headers.get('db')
        try:
            request.session.update(http.get_default_session(), db=db)
            auth = request.session.authenticate(request.session.db, username,
                                                password)
            user = request.env['res.users'].browse(auth)
            api_key = request.env.user.generate_api(username)
            datas = json.dumps({"Status": "auth successful",
                                "User": user.name,
                                "api-key": api_key})
            return request.make_response(data=datas)
        except:
            return ("<html><body><h2>wrong login credentials"
                    "</h2></body></html>")

    @http.route(['/get_medicine_details'], type='http', auth='none', methods=['GET'], csrf=False)
    def get_medicine_details(self, **kw):
        """This controller fetches product details based on product name and stock location"""
        api_key = request.httprequest.headers.get('api-key')
        auth_api = self.auth_api_key(api_key)

        if auth_api != True:
            return auth_api

        product_name = kw.get('product_name')
        stock_location_name = kw.get('stock_location_name')

        if not product_name or not stock_location_name:
            return ("<html><body><h2>Product name and Stock location name are required"
                    "</h2></body></html>")
        products = request.env['product.product'].sudo().search([('name', 'ilike', product_name)])
        for product in products:
            print(f"Product ID: {product.id}, Product Name: {product.name}")

        if not products:
            return json.dumps({'error': 'Product not found'})

        # Search for  stock locations with a name exact to the given stock_location_name
        stock_location = request.env['stock.location'].sudo().search([('complete_name', '=', stock_location_name)])

        if not stock_location:
            return json.dumps({'error': 'Stock location not found'})

        results = []

        # Loop through all matching products and stock locations to find the stock quant records
        for product in products:
            quants = request.env['stock.quant'].sudo().search(
                [('product_id', '=', product.id), ('location_id', '=', stock_location.id)])
            print('qants', quants)
            results.append({
                'product_id': product.id,
                'list_price': product.list_price,
                'dosage_form': product.dosage_form,
                'description': product.description,
                'product_name': product.name,
                'location_id': stock_location.id,
                'location_name': stock_location.complete_name,
                'quantity': quants.quantity,
            })
            print('result', results)

        return json.dumps(results)

    @http.route(['/update-inventory'], type='http', auth='none', methods=['POST'], csrf=False)
    def update_inventory(self, **kw):

        # data = request.httprequest.data.decode('utf-8')
        # print(data)
        api_key = request.httprequest.headers.get('api-key')
        # db = request.httprequest.headers.get('db')
        # login = request.httprequest.headers.get('login')
        # password = request.httprequest.headers.get('password')
        # url='http://localhost:8069/'
        # common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format(url))
        # uid = common.authenticate(db, username, password, {})
        # models = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(url))
        # with privilege
        # product_quant = models.execute_kw(db, uid, password, 'stock.quant', 'search_read', [[
        #         ('product_id', '=', product_id),
        #         ('location_id', '=', location_id)
        #     ]], {'fields': ['id', 'quantity'], 'limit': 1})
        #

        auth_api = self.auth_api_key(api_key)
        if auth_api != True:
            return auth_api
        try:
            # Parse incoming request data
            data = json.loads(request.httprequest.data.decode('utf-8'))
            print('recieved data', data)
            if len(data) == 0:
                response = {'error': 'Prescription data not provided'}
                return Response(json.dumps(response), status=200, mimetype='application/json')

            # Extract API key from headers
            api_key = request.httprequest.headers.get('api-key')

            # Authenticate API key
            auth_api = self.auth_api_key(api_key)
            if auth_api != True:
                return auth_api

            responses = []
            customer_location = request.env['stock.location'].sudo().search(
                [('complete_name', '=', 'Partners/Customers'), ('usage', '=', 'customer')], limit=1)
            destination_location_id = customer_location.id

            for item in data:
                product_id = item.get('productId')
                location_id = item.get('locationId')
                drug_name = item.get('drugName')
                list_price = item.get('listPrice')
                stock_location = item.get('stockLocation')
                quantity_to_reduce = item.get('quantity')

                # Search for the product quant
                product_quant = request.env['stock.quant'].sudo().search([
                    ('product_id', '=', product_id),
                    ('location_id', '=', location_id)
                ], limit=1)

                if not product_quant:
                    responses.append({
                        'status': 'error',
                        'product_id': product_id,
                        'location_id': location_id,
                        'message': 'Product not found in the specified location'
                    })
                    continue

                current_quantity = product_quant.quantity
                product = request.env['product.product'].sudo().search([('id', '=', 3406)])
                if current_quantity < quantity_to_reduce:
                    responses.append({
                        'status': 'error',
                        'product_id': product_id,
                        'location_id': location_id,
                        'message': 'Not enough quantity on hand to reduce'
                    })
                    continue

                new_quantity = current_quantity - quantity_to_reduce
                picking_type = request.env['stock.picking.type'].sudo().search([], limit=1)

                if not picking_type:
                    return {'error': 'Picking type not found'}

                stock_picking = request.env['stock.picking'].sudo().create({
                    'picking_type_id': picking_type.id,
                    'location_id': location_id,
                    'location_dest_id': destination_location_id,
                    'move_type': 'direct',
                })

                move = request.env['stock.move'].sudo().create({
                    'name': 'Stock Move for ' + product.name,
                    'product_id': product_id,
                    'product_uom_qty': quantity_to_reduce,
                    'product_uom': product.uom_id.id,
                    'picking_id': stock_picking.id,
                    'location_id': location_id,
                    'location_dest_id': destination_location_id,
                    'state': 'draft',
                    'company_id': request.env.company.id or 1

                })

                picking = request.env['stock.move.line'].sudo().create({
                    'move_id': move.id,
                    'product_id': product_id,
                    'product_uom_id': product.uom_id.id,
                    'quantity_product_uom': quantity_to_reduce,
                    'quantity': quantity_to_reduce,
                    'location_id': location_id,
                    'location_dest_id': destination_location_id,
                    'picking_id': 1,
                    'state': 'done'
                })
                if (picking):
                    stock_picking.action_assign()
                    stock_picking.state = 'assigned'
                    # # Confirm the stock picking
                    # stock_picking.action_confirm()
                    #
                    # # Process moves within the picking
                    # stock_picking.action_assign('done')
                    #
                    # # Validate and complete the picking
                    # stock_picking.button_validate()

                product_quant.sudo().write({
                    'quantity': new_quantity
                })

            responses.append({
                'status': 'success',
                'message': 'Medicine Dispensed Successfully'
            })

            return Response(json.dumps(responses), status=200, mimetype='application/json')

        except Exception as e:
            return Response(json.dumps({'status': 'error', 'message': str(e)}), status=500, mimetype='application/json')
