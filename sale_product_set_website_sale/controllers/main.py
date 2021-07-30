# -*- coding: utf-8 -*-
import base64
import re
from odoo import http, tools, _
from odoo.http import request
from odoo.addons.website.controllers.main import QueryURL
from odoo.addons.website_sale.controllers.main import WebsiteSale

from itertools import groupby

# from odoo.addons.sale.controllers.portal import CustomerPortal as customerportal
import json

import logging

from odoo.tools import mimetypes

_logger = logging.getLogger(__name__)

PPG = 6  # Product sets Per Page


class WebsiteSaleSets(WebsiteSale):

    def _get_compute_currency_and_context(self):
        pricelist_context = dict(request.env.context, force_company=request.website.company_id.id)

        if not pricelist_context.get('pricelist'):
            pricelist = request.website.get_current_pricelist_b2b()
            pricelist_context['pricelist'] = pricelist.id
        else:
            pricelist = request.env['product.pricelist'].sudo().browse(pricelist_context['pricelist'])

        from_currency = request.env.user.company_id.currency_id
        to_currency = pricelist.currency_id
        compute_currency = lambda price: from_currency.compute(price, to_currency)

        return compute_currency, pricelist_context, pricelist

    def _order_sets_check_access(self, order_id, access_token=None):
        if order_id is None:
            order = request.env['sale.order']
            order_sudo = order.sudo()
        else:
            order_sudo = request.env['sale.order'].sudo().browse([order_id]).exists()

        if order_sudo and (order_sudo.external_user_id != request.env.user or order_sudo.state != 'draft'):
            return False

        if not order_sudo:
            order_sudo = request.env['sale.order'].sudo().search([('state', '=', 'draft'),
                                                                  '|',
                                                                  ('external_user_id', '=', request.env.user.id),
                                                                  ('user_id', '=', request.env.user.id)], limit=1)
        if order_sudo:
            request.session.update({
                'sale_order_id': order_sudo.id,
                'active_id': order_sudo.id,
                'website_sale_current_pl': order_sudo.pricelist_id.id,
            })
        _logger.info("CHECK ACCESS (order_id=%s):%s=%s(partner_id=%s)" % (
        order_id, order_sudo.external_user_id, request.env.user, order_sudo and order_sudo.partner_id))
        # try:
        #     # order.check_access_rights('read')
        #     # order.check_access_rule('read')
        # except AccessError:
        #     if not access_token or not consteq(order_sudo.access_token, access_token):
        #         raise
        return order_sudo

    def _order_get_sets_page_view_values(self, order, access_token, **kwargs):
        order_invoice_lines = {il.product_id.id: il.invoice_id for il in order.invoice_ids.mapped('invoice_line_ids')}
        values = {
            'order': order,
            'order_invoice_lines': order_invoice_lines,
        }
        if access_token:
            values['no_breadcrumbs'] = True
            values['access_token'] = access_token
        values['portal_confirmation'] = order.get_portal_confirmation_action()

        if kwargs.get('error'):
            values['error'] = kwargs['error']
        if kwargs.get('warning'):
            values['warning'] = kwargs['warning']
        if kwargs.get('success'):
            values['success'] = kwargs['success']

        # history = request.session.get('my_orders_history', [])
        # values.update(get_records_pager(history, order))

        return values

    # move in partner !!!
    def _get_partner(self, partner_id=None, order=None, no_order=True, field=None, parent=None, search='', ppg=False,
                     access_token=None, **post):
        _logger.info(
            "PARTNER order=%s(%s):no_order=%s:partner_id=%s:search=%s:parent=%s" % (
            order, field, no_order, partner_id, search, parent))

        order_sudo = False

        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        if not no_order:
            if order:
                try:
                    order = int(order)
                except ValueError:
                    order = False
            if not order:
                order = request.session.get('sale_order_id') and request.session['sale_order_id'] or None

            order_sudo = self._order_sets_check_access(order, access_token=access_token)

        if partner_id:
            try:
                if isinstance(partner_id, (str, bytes)):
                    partner_id = re.findall(r'\b\d+\b', partner_id)
                    partner_id = list(map(int, list(filter(None, partner_id))))
            except ValueError:
                partner_id = False

        domain = [('country_id', '=', request.env.user.partner_id.country_id.id)]
        if request.env.user.partner_id.other_contact_ids and request.website.company_id.partner_id.id not in request.env.user.partner_id.mapped('other_contact_ids').mapped('parent_id'):
            other_contact_ids = []
            for work_id in request.env.user.partner_id.other_contact_ids:
                other_contact_ids.append(work_id.id)
            domain += [('id', 'in', other_contact_ids)]

        partners = request.env['res.partner'].sudo()
        users = request.env['hr.employee'].sudo()

        if search:
            domain += ['|', '|', '|', '|',
                       ('name', 'ilike', search),
                       ('display_name_bg', 'ilike', search),
                       ('display_name_el', 'ilike', search),
                       ('display_name_en', 'ilike', search),
                       ('vat', 'ilike', search)]

        if field in ['partner_id']:
            domain += [('is_company', '=', True)]
        elif field in ['assistant_contact_ids', 'partner_contact_id']:
            domain += [('is_company', '=', False)]
        elif field in ['partner_invoice_id']:
            domain += ['|', ('type', '=', 'invoice'), ('type', '=', 'contact')]
        elif field in ['partner_shipping_id']:
            domain += ['|', ('type', '=', 'delivery'), ('type', '=', 'contact')]
        elif field in ['partner_patient_id']:
            domain += [('is_company', '=', False), ('patient', '=', True)]

        if parent:
            if isinstance(parent, (list,)):
                parent = list(map(int, filter(None, parent)))
            else:
                try:
                    parent = int(parent)
                except ValueError:
                    parent = False
            parent_id = partners.browse(parent).mapped('parent_id')
            if parent_id:
                parent = parent_id.ids
            # check for attached contacts !!!
            domain += ['|', ('parent_id', 'in', parent), ('id', 'in', parent)]

        if field in ['assistant_user_ids']:
            partners = users
            domain = [('name', 'ilike', search)]

        _logger.info("DOMAIN %s:%s(%s)" % (domain, partners, partner_id))

        if partner_id:
            partner_id = partners.browse(partner_id)
            if len(partner_id.ids) > 1:
                return [{"id": x.id, "text": x.name} for x in partner_id]
            else:
                return {"id": partner_id.id, "text": partner_id.name}

        elif order_sudo and field:
            partner_id = getattr(order_sudo, field)
            if len(partner_id.ids) > 1:
                return [{"id": x.id, "text": x.name} for x in partner_id]
            else:
                return {"id": partner_id.id, "text": partner_id.name}

        return {
            'results': [{"id": x.id, "text": x.name} for x in partners.with_context(
                dict(request.env.context, search_show_all_positions={'is_set': True, 'set_value': False})).search(
                domain, limit=ppg)],
        }

    # move in product template !!!! To add paginator !!!! check the select2 paginator
    def get_product_template(self, force_model=None, template=None, product=None, lot=None, search='', limit=100, offset=False):
        if lot is not None and product is not None:
            company = request.website.company_id
            warehouse = request.env['stock.warehouse'].sudo().search([('company_id', '=', company.id)], limit=1)
            location = warehouse.lot_stock_id
            product = request.env['product.product'].sudo().browse(product)
            lot_obj = request.env['stock.production.lot'].sudo()
            if search:
                lot_id = lot_obj.search([('product_id', '=', product.id), "|", ('name', 'ilike', search), ('ref', 'ilike', search)], limit=1)
            else:
                lot_id = lot_obj.browse([lot])
            _logger.info("GET PRODUCT location=%s:product=%s:lot=%s" % (location.name, product, lot))
            return request.env['stock.quant'].sudo()._gather(product, location, lot_id=lot_id, strict=False)

        domain = []
        if template is not None:
            domain = [('product_tmpl_id', '=', template)]
        elif product is not None:
            domain = [('product_id', '=', product)]

        if search:
            domain += ['|', '|', ('default_code', 'ilike', search), ('name', 'ilike', search),
                       ('barcode', 'ilike', search)]
        _logger.info("DOMAIN PRODUCT %s(limit=%s, offset=%s)" % (domain, limit, offset))
        return request.env['product.product'].sudo().search(domain, limit=limit)

    # move in product template !!!!
    def _get_template_product(self, page=0, search='', ppg=False, access_token=None, **post):
        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        template = request.env['product.template'].sudo()
        product = request.env['product.product'].sudo()
        domain = []
        product_set_count = False
        found_in_product = False
        if search:
            # First searsh in products
            domain = ['|', '|', ('default_code', 'ilike', search.rstrip() + "%"), ('name', 'ilike', search),
                      ('barcode', 'ilike', search)]
            product_set_count = product.search_count(domain)
        _logger.info("SEARCH PRODUCT %s:%s" % (domain, product_set_count))
        if product_set_count:
            found_in_product = True
        else:
            product_set_count = template.search_count(domain)
        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        if search:
            post["search"] = search

        pager = request.website.pager(url='/shop/sets/product/get', total=product_set_count, page=page, step=ppg,
                                      scope=7, url_args=post)
        if found_in_product:
            values = product.with_context(display_default_code=False).search(domain, limit=ppg,
                                                                             offset=pager['offset'])
            new = product
            for current_template in values.mapped('product_tmpl_id'):
                # new |= current_template.product_variant_ids.filtered(lambda r: r == values[0])
                new |= current_template.product_variant_ids
            values = new
        else:
            new = product
            values = template.with_context(display_default_code=False).sudo().search(domain, limit=ppg,
                                                                                     offset=pager['offset'])
            for current_template in values:
                new |= current_template.product_variant_id
            values = new
        return product_set_count, pager, values

    # move to product set !!!
    def _get_product_sets(self, page=0, search='', ppg=False, access_token=None, **post):
        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        product_set = request.env['product.set'].sudo()
        product_set_count = product_set.product_set_count(search=search)
        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        if search:
            post["search"] = search

        pager = request.website.pager(url='/shop/sets/get', total=product_set_count, page=page, step=ppg, scope=7,
                                      url_args=post)
        values = product_set.with_context(display_default_code=False).current(limit=ppg, offset=pager['offset'],
                                                                              search=search)
        return product_set_count, pager, values

    def _get_order_data(self, order=None, page=0, search='', ppg=False, access_token=None, **post):
        if not request.website:
            return False, False, False

        pset_sudo = request.env['product.set'].sudo()
        products = request.env['sale.order.line'].sudo()

        if not order:
            order_id = request.session.get('sale_order_id') and request.session['sale_order_id'] or None
            order_sudo = self._order_sets_check_access(order_id, access_token=access_token)
        else:
            order_sudo = order

        # _logger.info("GET ORDER DATA _get_order_data=%s" % order_sudo and order_sudo.partner_id)
        if not order_sudo:
            order_sudo = request.website.sale_get_order_b2b(force_create=True, data_mode='new')
            # order_sudo = order_sudo.sudo()

        pset_lines = []
        product_sets = {}
        moves = order_sudo.order_line.sorted(lambda r: r.product_set_id.id)
        pset_qty = pset_sudo.get_count_product_set(moves)
        products_qty = {}
        pset_lines_products_qty = {}
        for product_set, lines in groupby(moves, lambda r: r.product_set_id):
            seve_lines = list(lines)
            if product_set:
                pset_lines.append(product_set)
                product_sets[product_set] = seve_lines
                for line in seve_lines:
                    if not pset_lines_products_qty.get(line.product_id):
                        pset_lines_products_qty[line.product_id] = 0.0
                    pset_lines_products_qty[line.product_id] += line.product_uom_qty
            else:
                for line in seve_lines:
                    products |= line
                    if not products_qty.get(line.product_id):
                        products_qty[line.product_id] = 0.0
                    products_qty[line.product_id] += line.product_uom_qty

        return order_sudo, request.env.user.partner_id.last_website_so_id, {
            'order_lines_psets': len(pset_lines) > 0,
            'order_lines_pset_lines': pset_lines,
            'order_lines_pset_uom_qty': pset_qty,
            'order_lines_products_sets': product_sets,
            'order_lines_pset_products_qty': pset_lines_products_qty,
            'order_lines_products_qty': products_qty,
            'order_lines_products': products,
        }

    @http.route([
        '/shop/sets/pager',
    ], type='http', auth="user", website=True)
    def get_inside_sets(self, page=0, search='', ppg=False, access_token=None, **post):
        pset_sudo = request.env['product.set'].sudo()
        product_set_count = pset_sudo.product_set_count(search=search)

        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
            post["ppg"] = ppg
        else:
            ppg = PPG

        if search:
            post["search"] = search

        pager = request.website.pager(url='/shop/sets/get', total=product_set_count, page=page, step=ppg, scope=7,
                                      url_args=post)
        return request.render("sale_product_set_website_sale.product_set", dict(pager=pager))

    @http.route([
        '/shop/sets',
        '/shop/sets/page/<int:page>'
    ], type='http', auth="user", website=True)
    def get_sets(self, count=False, page=0, search='', ppg=False, access_token=None, **post):
        # if not request.website:
        #     request.redirect("/my/home")
        # init price list first and clear it from website configurations
        if request.session.get('website_sale_current_pl'):
            request.session.pop('website_sale_current_pl')
        # get price list from logged partner
        request.session.update({
            'website_sale_current_pl': request.website.get_current_pricelist_b2b().id,
        })
        _logger.info("INIT PAGE count=%s:page=%s:search=%s" % (count, page, search))
        if count:
            return request.make_response(
                json.dumps(
                    request.env['product.set'].sudo().with_context(display_default_code=False).current().mapped("id")))

        keep = QueryURL('/shop/sets', search=search)
        # compute_currency, pricelist_context, pricelist = self._get_compute_currency_and_context()
        # product_set_count, product_set_pager, product_set_values = self._get_product_sets(page=page, search=search,
        #                                                                                   ppg=ppg,
        #                                                                                   access_token=access_token,
        #                                                                                   **post)
        # product_template_count, product_pager, product_values = self._get_template_product(page=page, search=search,
        #                                                                                    ppg=ppg,
        #                                                                                    access_token=access_token,
        #                                                                                    **post)
        order, last_order, sale_order_line = self._get_order_data(page=page,
                                                                  ppg=ppg,
                                                                  access_token=access_token,
                                                                  **post)
        _logger.info("INITIAL ORDER GET %s" % order and order.partner_id)
        if order.pricelist_id and order.pricelist_id.id != request.session.get('website_sale_current_pl'):
            request.session.update({
                'website_sale_current_pl': order.pricelist_id.id,
            })
        # request.session.update({
        #     'website_sale_current_pl': request.website.get_current_pricelist_b2b().id,
        # })
        return request.render("sale_product_set_website_sale.product_set", dict(
            sale_order_line,
            # product_sets=product_set_values,
            # products=product_values,
            # pset_pager=product_set_pager,
            # product_pager=product_pager,
            # pset_count=product_set_count,
            # product_count=product_template_count,
            orders=order,
            # last_orders=last_order,
            # opened=product_set_values.filtered(lambda r: r.state == 'draft'),
            keep=keep,
            count=None,
            # compute_currency=compute_currency,
            search=search,
            cart_quantity=order and sum([x.cart_quantity for x in order]) or 0,
            portal_confirmation='sign' if order and not order.customer_signature else False,
        ))

    @http.route([
        '/shop/sets/get',
        '/shop/sets/get/page/<int:page>'
    ], type='http', auth="user", website=True)
    def get_inside_sets(self, page=0, search='', ppg=False, access_token=None, **post):
        keep = QueryURL('/shop/sets/get', search=search)
        product_set_count, product_set_pager, values = self._get_product_sets(page=page, search=search, ppg=ppg,
                                                                              access_token=access_token, **post)
        product_template_count, product_pager, product_values = self._get_template_product(page=page, search=search,
                                                                                           ppg=ppg,
                                                                                           access_token=access_token,
                                                                                           **post)
        compute_currency, pricelist_context, pricelist = self._get_compute_currency_and_context()

        return request.render("sale_product_set_website_sale.own_product_set", dict(
            product_sets=values,
            products=product_values,
            pset_pager=product_set_pager,
            product_pager=product_pager,
            pset_count=product_set_count,
            product_count=product_template_count,
            opened=values.filtered(lambda r: r.state == 'draft'),
            keep=keep,
            count=None,
            compute_currency=compute_currency,
            search=search))

    @http.route([
        '/shop/sets/product/get',
        '/shop/sets/product/get/page/<int:page>'
    ], type='http', auth="user", website=True)
    def get_inside_products(self, page=0, search='', ppg=False, access_token=None, **post):
        keep = QueryURL('/shop/sets/product/get', search=search)
        product_template_count, product_pager, product_values = self._get_template_product(page=page, search=search,
                                                                                           ppg=ppg,
                                                                                           access_token=access_token,
                                                                                           **post)
        compute_currency, pricelist_context, pricelist = self._get_compute_currency_and_context()

        return request.render("sale_product_set_website_sale.own_product_template", dict(
            products=product_values,
            pager=product_pager,
            pset_count=product_template_count,
            keep=keep,
            count=None,
            compute_currency=compute_currency,
            search=search))

    @http.route([
        '/shop/sets/my/orders',
        '/shop/sets/my/orders/page/<int:page>'
    ], type='http', auth="user", website=True)
    def get_sets_my_orders(self, order=None, access_token=None, **kw):
        SaleOrder = request.env['sale.order']
        sale_page = 1
        domain = [('state', '=', 'draft'), ('external_user_id', '=', request.env.user.id)]
        order_count = SaleOrder.search_count(domain)
        sale_order_pager = request.website.pager(
            url="/shop/sets/my/orders",
            total=order_count,
            page=sale_page,
            step=PPG
        )
        searchbar_sorting = {
            'date': {'label': _('Order Date'), 'order': 'date_order desc'},
            'name': {'label': _('Reference'), 'order': 'name'},
            'stage': {'label': _('Stage'), 'order': 'state'},
        }
        sort_order = searchbar_sorting['date']['order']
        orders = SaleOrder.search(domain, order=sort_order, limit=PPG, offset=sale_order_pager['offset'])

        if orders:
            request.session.update({
                'sale_order_id': orders.sorted(lambda r: r.date_order)[-1].id,
                'active_id': orders.sorted(lambda r: r.date_order)[-1].id,
            })
        return request.render("sale_product_set_website_sale.portal_my_orders", dict(
            orders=orders.sudo(),
            # pager_sale=sale_order_pager,
        ))

    # routes for select2
    @http.route([
        '/shop/sets/get/order',
        '/shop/sets/get/order/<int:order>'
    ], type='json', auth="user", website=True)
    def get_sets_get_order(self, order=None, orders=None, ppg=False, search=None, access_token=None, **kw):
        order_search_sudo = request.env['sale.order'].sudo()
        _logger.info("GET SALE ORDER order=%s, orders=%s, ppg=%s, search=%s, access_token=%s" % (
        order, orders, ppg, search, access_token))

        if order:
            try:
                order = int(order)
            except ValueError:
                order = False

        if order and not orders:
            order_sudo = self._order_sets_check_access(order, access_token=access_token)
            _logger.info("GET SALE ORDER return order=%s, partner_id=%s" % (order_sudo, order_sudo.partner_id))
            if not order_sudo:
                return {"id": 0, "text": _("You are not access right")}

            return {"id": order_sudo.id, "text": order_sudo.name}

        elif orders:
            domain = [('state', '=', 'draft'), ('external_user_id', '=', request.env.user.id)]
            if search:
                domain += [('name', 'ilike', search)]
            if ppg:
                try:
                    ppg = int(ppg)
                except ValueError:
                    ppg = PPG
                kw["ppg"] = ppg
            else:
                ppg = PPG

            return {
                'results': [{"id": x.id, "text": x.name} for x in order_search_sudo.search(domain, limit=ppg)],
            }
        return False

    @http.route([
        '/shop/sets/my/order',
        '/shop/sets/my/order/<int:order>'
    ], type='http', auth="user", website=True)
    def get_sets_order_page(self, order_id=None, page=0, get_order_id=None, get_order_lines=None, get_order=None,
                            get_page=None, ppg=False, access_token=None, orders=None, **kw):
        _logger.info("GET MY SALE ORDER order=%s, orders=%s, ppg=%s, search=%s, access_token=%s" % (
        order_id, orders, ppg, get_page, access_token))

        if order_id:
            try:
                order_id = int(order_id)
            except ValueError:
                order_id = False

        if not order_id:
            order_id = request.session.get('sale_order_id') and request.session['sale_order_id'] or None

        order_sudo = self._order_sets_check_access(order_id, access_token=access_token)
        _logger.info("RETURN MY ORDER order_id=%s:order=%s(%s)" % (order_id, order_sudo, order_sudo.partner_id))

        if get_order_id:
            return request.make_response(json.dumps({'order_id': order_sudo and order_sudo.id or False}))

        if get_order or get_order_lines:
            order, last_order, sale_order_line = self._get_order_data(order=order_sudo, access_token=access_token, **kw)

            if get_page and get_page.find('.') == -1:
                get_page = "sale_product_set_website_sale.%s" % get_page

            if not get_page:
                if get_order:
                    get_page = 'own_sale_order'
                elif get_order_lines:
                    get_page = 'own_sale_order_line'
                else:
                    get_page = 'own_sale_order'

            return request.render(get_page, dict(
                sale_order_line,
                orders=order,
                last_orders=last_order,
                doc=order,
                portal_confirmation='sign' if order and not order.customer_signature else False,
            ))

        # _logger.info("SESSION %s(%s):%s" % (order, access_token, order_sudo))
        values = self._order_get_sets_page_view_values(order_sudo, access_token, **kw)
        return request.render("sale_product_set_website_sale.portal_order_page", values)

    @http.route([
        '/shop/sets/my/quotes/accept'
    ], type='json', auth="public", website=True)
    def portal_quote_accept(self, res_id, access_token=None, partner_name=None, signature=None):

        if not signature:
            return {'error': _('Signature is missing.')}

        if res_id:
            try:
                res_id = int(res_id)
            except ValueError:
                res_id = False

        if not res_id:
            res_id = request.session.get('sale_order_id') and request.session['sale_order_id'] or None

        order_sudo = self._order_sets_check_access(res_id, access_token=access_token)
        # _logger.info("SIGNATURE ACCESS order=%s(%s)" % (order_sudo, order_sudo.patner_id))

        if not order_sudo:
            return {'error': _('Invalid order')}

        # _logger.info("SIGN %s" % signature)
        order_sudo.write({"customer_signature": base64.b64encode(base64.b64decode(signature))})

        return {
            'success': _('Your Order has been sing. Please validate to save.'),
            'redirect_url': '/shop/sets/my/orders/%s?%s' % (
            order_sudo.id, access_token and 'access_token=%s' % order_sudo.access_token or ''),
        }

    @http.route([
        '/shop/sets/uploaded',
    ], type='http', auth="public", website=True)
    def upload_files(self, access_token=None, **post):
        sale_order_id = post.get('sale_order_id')
        try:
            sale_order_id = int(sale_order_id)
        except ValueError:
            sale_order_id = False
        order_sudo = self._order_sets_check_access(sale_order_id, access_token=access_token)

        if post.get('attachment', False):
            attachments_obj = request.env['ir.attachment'].sudo()
            name = post.get('attachment').filename
            file = post.get('attachment')
            if request.env['sale.order'].sudo().browse(sale_order_id).exists():
                file.seek(0)
                attachment = file.read()
                # _logger.info("READ FILE %s(%s)" % (base64.b64encode(attachment), mimetypes.guess_mimetype(attachment)))
                # file.seek(0)
                attachment_id = attachments_obj.create({
                    'name': name,
                    'datas_fname': name,
                    'res_name': name,
                    'type': 'binary',
                    'res_model': 'sale.order',
                    'mimetype': mimetypes.guess_mimetype(attachment),
                    'res_id': sale_order_id,
                    'datas': base64.b64encode(attachment),
                })
                values = {
                    'files': attachments_obj.search([('res_model', '=', 'sale.order'), ('res_id', '=', sale_order_id)])
                }
                # return request.render("sale_product_set_website_sale.portal_order_page", values)

        values = {
            'files': attachments_obj.search([('res_model', '=', 'sale.order'), ('res_id', '=', sale_order_id)])
        }
        # return request.render("sale_product_set_website_sale.portal_order_page", values)

        # return thumbnail icons
        
        
    @http.route([
        '/shop/sets/my/orders/pdf/<int:order_id>'
    ], type='http', auth="public", website=True)
    def portal_order_report(self, order_id, access_token=None, **kw):
        order_sudo = self._order_sets_check_access(order_id, access_token)

        if not order_sudo:
            return request.redirect('/shop/sets')

        # print report as sudo, since it require access to taxes, payment term, ... and portal
        # does not have those access rights.
        pdf = request.env.ref('sale_product_set_website_sale.action_report_saleorder_sets').sudo().render_qweb_pdf(
            [order_sudo.id])[0]
        pdfhttpheaders = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', len(pdf)),
        ]
        return request.make_response(pdf, headers=pdfhttpheaders)

    @http.route([
        '/shop/sets/get/partner'
    ], type='json', auth="user", website=True, csrf=False)
    def sets_get_partner(self, partner_id=None, order=None, field=None, search='', ppg=False, **post):
        return self._get_partner(partner_id=partner_id, order=order, field=field, search=search, ppg=ppg, **post)

    @http.route([
        '/shop/sets/partner',
        '/shop/sets/partner/<int:partner_id>',
        '/shop/sets/partner/parent/<int:parent>',
    ], type='json', auth="user", website=True, csrf=False)
    def sets_get_order_partner(self, partner_id=None, order=None, field=None, parent=None, search='', ppg=False,
                               **post):
        return self._get_partner(partner_id=partner_id, order=order, field=field, parent=parent, search=search, ppg=ppg,
                                 **post)

    # remove after optimisation
    @http.route([
        '/shop/sets/template'
    ], type='json', auth="public", website=True, csrf=False)
    def sets_get_products_template(self, template=None, product=None, lot=None, search='', page=False, ppg=False, **post):
        _logger.info("DATA template=%s:product=%s:lot=%s" % (template, product, lot))

        if template:
            try:
                template = int(template)
            except ValueError:
                template = False

        if product:
            try:
                product = int(product)
            except ValueError:
                product = False

        if lot:
            try:
                lot = int(lot)
            except ValueError:
                lot = False

        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
        else:
            ppg = PPG

        product_lot_ids = self.get_product_template(template=template, product=product, lot=lot, search=search, limit=ppg, offset=page)
        return {
            "results": [{"id": x.id, "text": x.with_context(display_default_code=True).display_name} for x in
                        product_lot_ids],
        }

    # remove after optimisation
    @http.route([
        '/shop/sets/product',
        '/shop/sets/product/<int:product>',
    ], type='json', auth="user", website=True, csrf=False)
    def sets_get_products_product(self, product=None, template=None, search='', page=1, ppg=False, **post):
        product_sudo = request.env['product.product'].sudo()

        if product:
            try:
                product = int(product)
            except ValueError:
                product = False

        if product:
            product_id = product_sudo.browse(product)
            if not product_id:
                return {}
            elif len(product_id.ids) > 1:
                return [{'id': x.id, 'text': x.with_context(display_default_code=True).display_name} for x in
                        product_id]
            else:
                return {'id': product_id.id, 'text': product_id.with_context(display_default_code=True).display_name}

        if template:
            try:
                template = int(template)
            except ValueError:
                template = False
        product_lot_ids = self.get_product_template(template=template, product=product, search=search, limit=ppg, offset=page)

        return {
            "results": [{'id': x.id, 'text': x.with_context(display_default_code=True).display_name}
                        for x in product_lot_ids],
        }

    @http.route([
        '/shop/sets/product/lot',
        '/shop/sets/product/lot/<int:lot>',
    ], type='json', auth="user", website=True, csrf=False)
    def sets_get_products_lot(self, lot=None, product=None, force_model=None, search='', page=False, ppg=False, **post):
        _logger.info("LOT product=%s, lot=%s" % (product, lot))
        pset_sudo = request.env['product.set'].sudo()
        stock_product_lot_sudo = request.env['stock.production.lot'].sudo()

        if product:
            try:
                product = int(product)
            except ValueError:
                product = False

        if lot:
            try:
                lot = int(lot)
            except ValueError:
                lot = False

        if lot:
            lot = stock_product_lot_sudo.browse(lot)
            if not lot:
                return {}
            elif len(lot.ids) > 1:
                return [{"id": x.id, "text": x.display_name} for x in lot]
            else:
                return {"id": lot.id, "text": lot.display_name}

        if lot is None:
            lot = search

        if ppg:
            try:
                ppg = int(ppg)
            except ValueError:
                ppg = PPG
        else:
            ppg = PPG

        _logger.info("DATA product=%s:lot=%s:search=%s" % (product, lot, search))
        product_lot_ids = self.get_product_template(product=product, lot=lot, search=search, limit=ppg, offset=page, force_model=force_model)
        _logger.info("RETURN %s" % product_lot_ids)
        return {
            "results": [{"id": x.id, "text": x.with_context(display_default_code=True).display_name} for x in
                        product_lot_ids.mapped('lot_id')],
        }

    # Remove after test
    @http.route([
        '/shop/sets/get/product/lot'
    ], type='json', auth="user", website=True, csrf=False)
    def sets_get_product_lot(self, lot=None, **post):
        stock_product_lot_sudo = request.env['stock.production.lot'].sudo()
        try:
            lot = int(lot)
        except ValueError:
            lot = False
        if not lot:
            return False
        lot = stock_product_lot_sudo.browse(lot)
        return {"id": lot.id, "text": lot.display_name}

    # remove after test

    @http.route([
        '/shop/sets/opened',
    ], type='json', auth="user", website=True)
    def get_opened(self, opened=True, **kw):
        ctx = dict(kw['kwargs']['context'])
        pset_sudo = request.env['product.set'].sudo()

        # _logger.info("Context %s:%s:%s" % (ctx, request.context, kw))
        if ctx.get('display_product_set_product', False):
            res = pset_sudo.with_context(display_product_set_opened=True).current_set_products()
            return res and [res.mapped('id')[0], [x.id for x in res.mapped('set_lines').mapped('product_id')]] or False
        else:
            res = pset_sudo.with_context(display_product_set_opened=True).current()
            return res and res.mapped("id") or False

    @http.route([
        '/shop/sets/remove/<model("product.set"):sets>'
    ], type='json', auth="user", website=True)
    def rm_sets(self, sets, **kw):
        pset_sudo = request.env['product.set'].sudo()

        if sets and sets.state == 'draft':
            sets.active = False
            sets.state = 'freeze'
            res = pset_sudo.with_context(display_product_set_opened=True).current()
            return res and res.mapped("id") or False
        return sets and sets.id or False

    @http.route([
        '/shop/sets/product/add/<model("product.set"):sets>/<model("product.product"):product>'
    ], type='json', auth="user", website=True)
    def add_to_sets(self, product_set_id, product_id, price=False, **kw):
        product_sudo = request.env['product.product'].sudo()
        pset_sudo = request.env['product.set'].sudo()

        compute_currency, pricelist_context, pl = self._get_compute_currency_and_context()
        p = product_sudo.with_context(pricelist_context).browse(product_id)

        if not price:
            price = p.website_price

        if request.website.is_public_user():
            partner = request.website.company_id.partner_id
        else:
            partner = request.env.user.partner_id

        if partner.parent_id:
            partner = partner.parent_id

        return pset_sudo._add_to_set(
            product_id,
            product_set_id,
            partner,
            pl.id,
            pl.currency_id.id,
            price,
            request.website.id,
        )

    @http.route([
        '/shop/sets/product/remove/<model("product.set"):sets>/<model("product.product"):product>'
    ], type='json', auth="user", website=True)
    def rm_from_sets(self, product_set_id, product=False, **kw):
        # _logger.info("Remove %s:%s" % (sets, product and product.id or product))
        if product_set_id:
            product_set_id._rm_from_set(product_set_id, product)
        return product_set_id and product_set_id.id or False

    @http.route([
        '/shop/sets/state/<model("product.set"):sets>'
    ], type='json', auth="user", website=True)
    def sets_state(self, sets, state, **kw):
        sets.state = state
        return sets.state

    @http.route([
        '/shop/sets/duplicate/<model("product.set"):sets>'
    ], type='json', auth="user", website=True)
    def sets_copy(self, sets, **kw):
        res = False
        if sets and sets.state == 'draft':
            sequence_code = request.env['ir.sequence'].sudo().next_by_code('product.set')
            res = sets.copy({'code': sequence_code, 'name': sets.name.replace(sets.code, sequence_code)})
            for row in sets.set_lines:
                row.copy({'product_set_id': res.id})
            sets.state = 'freeze'
        return res and res.id or False

    @http.route([
        '/shop/sets/cart/update_json'
    ], type='json', auth="user", methods=['POST'], website=True, csrf=False)
    def sets_update_json(self, product_set_id=None, product_ids=None, set_qty=None, partners=None, patient=None,
                         data_mode=None, display=True, **kw):
        # force remove last order
        force_pricelist = False
        partner = False
        sale_order_id = False
        partner_sudo = request.env['res.partner'].sudo()
        data, new = request.website.\
            with_context(dict(request.env.context, partners=partners))._parce_data_json()
        if data.get('partner_id'):
            partner = partner_sudo.browse(data['partner_id'])
            force_pricelist = partner.with_context(dict(request._context, force_company=request.website.company_id.id)).property_product_pricelist.id
        if data.get('id'):
            sale_order_id = data['id']
        order = request.website.with_context(dict(request.env.context, partners=data, new_partners=new)).\
            sale_get_order_b2b(sale_order_id=sale_order_id, data_mode=data_mode, partner=partner, force_create=True, 
                               force_pricelist=force_pricelist)

        # order.user_id = request.env.user  # use user aka salesperson
        if not product_set_id and not product_ids and not partners:
            return {'display': display}

        value = order.with_context(dict(request._context, force_company=request.website.company_id.id))._set_cart_update(product_set_id=product_set_id, product_ids=product_ids, set_qty=set_qty,
                                       partners=data, new_partners=new, patient=patient, data_mode=data_mode, **kw)
        value['cart_quantity'] = order.cart_quantity
        value['display'] = display

        if not display:
            return value

        from_currency = order.company_id.currency_id
        to_currency = order.pricelist_id.currency_id
        value['website_sale.cart_lines'] = request.env['ir.ui.view'].render_template("website_sale.cart_lines", {
            'website_sale_order': order,
            'compute_currency': lambda price: from_currency.compute(price, to_currency),
            'suggested_products': order._cart_accessories()
        })
        return value

    @http.route([
        '/shop/sets/cart/validate_json'
    ], type='json', auth="user", methods=['POST'], website=True, csrf=False)
    def sets_validate_json(self, product_set_id=None, product_ids=None, set_qty=None, partners=None, patient=None,
                           data_mode=None, display=True, **kw):
        partner = False
        sale_order_id = False
        partner_sudo = request.env['res.partner'].sudo()
        data, new = request.website.with_context(dict(request.env.context, partners=partners))._parce_data_json()
        if data.get('partner_id'):
            partner = partner_sudo.browse(data['partner_id'])
        if data.get('id'):
            sale_order_id = data['id']
        order = request.website.with_context(dict(request.env.context, partners=data, new_partners=new)).\
            sale_get_order_b2b(sale_order_id=sale_order_id, data_mode=data_mode, partner=partner)
        value = order.with_context(dict(request._context, force_company=request.website.company_id.id))._set_cart_validate(product_set_id=product_set_id, product_ids=product_ids, set_qty=set_qty,
                                         partners=data, new_partners=new, patient=patient, data_mode=data_mode, **kw)
        value.update({'display': display})
        # create new
        value = self.sets_new_card_json(partners=None, data_mode='new', display=True, **kw)
        return value

    @http.route([
        '/shop/sets/cart/new_card_json'
    ], type='json', auth="user", methods=['POST'], website=True, csrf=False)
    def sets_new_card_json(self, partners=None, data_mode=None, display=True, **kw):
        _logger.info("NEW ORDER partners=%s, data_mode=%s, display=%s" % (partners, data_mode, display))
        request.website.sale_reset()
        order = request.website.with_context(dict(request.env.context, partners=partners)).sale_get_order_b2b(force_create=True, data_mode=data_mode)
        # order.user_id = request.env.user
        return {
            "sale_order_id": order.id,
            "cart_quantity": 0,
            "last_website_so_id": request.env.user.partner_id.last_website_so_id.id,
            "display": display,
        }

    @http.route([
        '/shop/sets/modal/<model("product.set"):product_sets>'
    ], type='json', auth="user", methods=['POST'], website=True)
    def prodset_modal(self, product_sets=None, **post):
        if not product_sets:
            return False

        error = dict()
        error_message = []
        if not product_sets:
            error['product_sets'] = None
            error_message.append(_('Invalid Product Set ID. Please ask Administrator to check!'))

        return request.env['ir.ui.view'].render_template("sale_product_set_website_sale.prodset_modal", {
            'name': product_sets and product_sets.name or None,
            'code': product_sets and product_sets.code or None,
            'error': error,
            'error_message': error_message,
            'kw': post,
        })

    @http.route([
        '/shop/sets/update_desc/<model("product.set"):product_sets>'
    ], type='json', auth="user", methods=['POST'], website=True, multilang=False)
    def sets_description_update_json(self, product_sets, name=None, code=None, lang=None, **kw):
        # _logger.info("post %s:%s:%s:%s:%s" % (product_sets, name, code, kw))
        if lang:
            request.website = request.website.with_context(lang=lang)
        # product_set = request.env['product.set'].browse(product_set_id)
        if product_sets and name and code:
            res = product_sets.write({'name': name, 'code': code})
            return res and product_sets.id or False
        return product_sets and product_sets.id or False
