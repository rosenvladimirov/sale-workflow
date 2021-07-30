# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


from odoo import api, models, fields, _
from odoo.http import request
from odoo.exceptions import UserError
from odoo.osv import expression
from datetime import datetime
from dateutil.relativedelta import relativedelta

import logging
_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_empty_cart = fields.Boolean('Empty Cart', compute='_compute_empty_cart', search='_search_empty_cart')
    is_product_set_card = fields.Boolean('Product set card')
    external_user_id = fields.Many2one('res.users', 'External user with portal access')

    @api.model
    def _order_lines_sets_layouted(self, category, qty, unit_price, lines, split_sets):
        rtrn = super(SaleOrder, self)._order_lines_sets_layouted(category, qty, unit_price, lines, split_sets)
        lots = ""
        lot_ids = {}
        if lines:
            for line in lines:
                if not line.lot_id:
                    continue
                if not lot_ids.get(line.lot_id):
                    lot_ids[line.lot_id] = 0
                lot_ids[line.lot_id] += line.product_uom_qty
            if lot_ids:
                lots += "; ".join(["%s: %s" % (k.name, v) for k, v in lot_ids.items()])
        rtrn.update({
            'lots': lots,
        })
        # _logger.info("LOTS %s(%s)" % (rtrn, lines))
        return rtrn

    @api.multi
    @api.depends('team_id.team_type', 'date_order', 'order_line', 'state', 'partner_id')
    def _compute_empty_cart(self):
        abandoned_delay = float(self.env['ir.config_parameter'].sudo().get_param('website_sale.cart_abandoned_delay', '1.0'))
        abandoned_datetime = fields.Datetime.to_string(datetime.utcnow() - relativedelta(hours=abandoned_delay))
        for order in self:
            domain = order.date_order and order.date_order <= abandoned_datetime and order.team_id.team_type == 'website' and order.state == 'draft' and order.partner_id.id != self.env.ref('base.public_partner').id and len(order.order_line.ids) == 0
            order.is_empty_cart = bool(domain)

    def _search_empty_cart(self, operator, value):
        abandoned_delay = float(self.env['ir.config_parameter'].sudo().get_param('website_sale.cart_abandoned_delay', '1.0'))
        abandoned_datetime = fields.Datetime.to_string(datetime.utcnow() - relativedelta(hours=abandoned_delay))
        abandoned_domain = expression.normalize_domain([
            ('date_order', '<=', abandoned_datetime),
            ('team_id.team_type', '=', 'website'),
            ('state', '=', 'draft'),
            ('partner_id', '!=', self.env.ref('base.public_partner').id),
            ('order_line', '=', False)
        ])
        # is_empty domain possibilities
        if (operator not in expression.NEGATIVE_TERM_OPERATORS and value) or (operator in expression.NEGATIVE_TERM_OPERATORS and not value):
            return abandoned_domain
        return expression.distribute_not(['!'] + abandoned_domain)  # negative domain

    @api.multi
    def action_server_unlink_empty_cards(self):
        pass

    @api.multi
    def action_unlink_empty_cards(self, force_purge=True):
        if force_purge:
            abandoned_domain = expression.normalize_domain([
                ('team_id.team_type', '=', 'website'),
                ('state', '=', 'draft'),
                ('partner_id', '!=', self.env.ref('base.public_partner').id),
                ('order_line', '=', False)
            ])
            records = self.search(abandoned_domain)
        else:
            records = self.filtered(lambda r: r.is_empty_cart)
        _logger.info("PURGE %s" % records)
        for record in records:
            record.unlink()
        return self

    @api.multi
    def _set_cart_update(self, product_set_id=None, product_ids=None, set_qty=None, data_mode=None, partners=None, new_partners=None, patient=None, **kwargs):
        # _logger.info("JSON SALE ORDER data_mode=%s, product_set_id=%s, product_ids=%s, set_qty=%s, partners=%s, patient=%s" % (data_mode, product_set_id, product_ids, set_qty, partners, patient))
        """ Add or set product quantity, add_qty can be negative """
        self.ensure_one()
        quantity = 1
        try:
            if set_qty:
                quantity = float(set_qty)
        except ValueError:
            quantity = 1

        if self.state != 'draft':
            request.session['sale_order_id'] = None
            raise UserError(_('It is forbidden to modify a sales order which is not in draft status'))

        # if new_partners:
        #     for key, val in new_partners.items():
        #         _logger.info("KEY %s" % getattr(self, key))
        #         res = getattr(self, key).create({'name': val})
        #         partners.update({key: res.id})
        # if partners:
        #     _logger.info("PARTNERS %s" % partners)
        #     self.write(partners)
        if self.partner_patient_id and not self.patient_name:
            self._change_partner_patient_id()

        if product_set_id:
            product_set = self.env['product.set'].sudo().browse(product_set_id)
            for qty in range(0, int(quantity)):
                values = []
                wizard_product_set = self.env['product.set.add'].sudo()
                sequence = 0
                for products in product_ids:
                    product, value = list(products.items())[0]
                    qty_product = value[1] != '' and value[1] or '1.0'
                    qty_product = float(qty_product)
                    product_id = self.env['product.product'].sudo().browse(int(product))
                    sequence += 1
                    # _logger.info("VALUES %s" % value)
                    values.append((0, False, {
                        'product_tmpl_id': False,
                        'product_id': int(product),
                        'lot_id': value[0] and int(value[0]) or False,
                        'pricelist_id': self.pricelist_id.id,
                        'quantity': qty_product/quantity,
                        'product_set_id': product_set_id,
                        'product_uom': product_id.uom_id.id,
                        'sequence': sequence,
                        'type': product_set.type,
                        'company_id': self.company_id.id,
                        'currency_id': self.pricelist_id.currency_id.id,
                    }))
                wizard_product_set_id = wizard_product_set.with_context(dict(self._context, company_test=True)).create({
                    'product_set_id': product_set_id,
                    'partner_id': self.partner_id.id,
                    'partner_shipping_id': self.partner_shipping_id.id,
                    'fiscal_position_id': self.fiscal_position_id.id,
                    'company_id': self.company_id.id,
                    'pricelist_id': self.pricelist_id.id,
                    'currency_id': self.pricelist_id.currency_id.id,
                    'quantity': 1,
                    'set_lines': values,
                })
            # _logger.info("WIZARDS %s:%s" % (wizard_product_set_id, values))
            if data_mode == 'edit':
                wizard_product_set_id.with_context(dict(self._context, order_id=self.id, active_id=self.id, force_mode='sale', company_test=True)).sale_add_set()
            if quantity == 0 or data_mode == 'save':
                self.sets_line.filtered(lambda r: r.product_set_id == product_set).unlink()
                self.order_line.filtered(lambda r: r.product_set_id == product_set).unlink()
            self.cart_quantity = sum([x.product_uom_qty for x in self.order_line])

        if not product_set_id and product_ids:
            for products in product_ids:
                product, value = list(products.items())[0]
                product_id = self.env['product.product'].sudo().browse(int(product))
                product_uom_qty = float(value[1])
                if product_uom_qty == 0 or data_mode == 'save':
                    self.order_line.filtered(lambda r: r.product_id == product_id and not r.product_set_id).unlink()
                else:
                    values = {
                        'product_id': int(product),
                        'lot_id': value[0] and int(value[0]) or False,
                        'product_uom_qty': product_uom_qty,
                        'product_set_id': product_set_id,
                        'product_uom': product_id.uom_id.id,
                        'order_id': self.id,
                    }
                    _logger.info("WRITE %s" % values)
                    self.env['sale.order.line'].create(values)
            self.cart_quantity = sum([x.product_uom_qty for x in self.order_line])

        # _logger.info("SALE ORDER DATA %s:%s" % (partners, patient))
        return {"sale_order_id": self.id, "cart_quantity": self.cart_quantity, "quantity": quantity, "last_website_so_id": request.env.user.partner_id.last_website_so_id.id, "results": {'id': self.id, 'text': self.name}}

    @api.multi
    def _set_cart_validate(self, product_set_id=None, product_ids=None, set_qty=0, partners=None, patient=None, data_mode=None, **kwargs):
        self._set_cart_update(product_set_id=product_set_id, product_ids=product_ids, set_qty=set_qty, partners=partners, patient=patient, data_mode=data_mode, **kwargs)
        self.ensure_one()
        # Validate order
        if self.order_line:
            self.action_confirm()
            # Bloc the advances print properties
            if self.product_prop_static_id:
                self.product_prop_static_id.use_price_unit = False
                self.product_prop_static_id.use_tax_id = False
                self.product_prop_static_id.use_price_subtotal = False
                self.product_prop_static_id.use_price_total = False
            # Try to Passing lots on pickings
            for picking in self.mapped('picking_ids'):
                picking.action_assign()
                # force setting print properties
        return {"sale_order_id": self.id, "cart_quantity": self.cart_quantity, "last_website_so_id": self.env.user.partner_id.last_website_so_id.id, "results": {'id': self.id, 'text': self.name}}
