# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging
from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)


class SaleOrderLineDate(models.Model):
    _inherit = "sale.order.line.dates"

    product_set_id = fields.Many2one('product.set', 'Product set')
    type_of_group = fields.Selection([
        ('requested', _('Requested dates')),
        ('template', _('Product template')),
        ('both', _('Both'))
    ], string='Type of product set', default='requested')

    @api.onchange('product_set_id')
    @api.depends('requested_sales_ids')
    def onchange_product_set_id(self):
        for record in self:
            if record.product_set_id:
                for line in record.requested_sales_ids:
                    line.product_set_id = record.product_set_id

    def _data_line_product_set_id(self, line, pricelist_id):
        product_id = line.product_id
        return {
            'product_id': product_id.id,
            'product_tmpl_id': product_id.product_tmpl_id.id,
            'product_uom': product_id.uom_id.id,
            'quantity': line.product_uom_qty,
            'pricelist_id': pricelist_id,
        }

    def _data_product_set_id(self, vals):
        name = False
        set_lines = []
        partner = self.env.user.company_id.partner_id
        addr = partner.address_get(['delivery', 'invoice'])
        pricelist_id = vals.setdefault('pricelist_id',
                                       partner.property_product_pricelist and partner.property_product_pricelist.id)
        if len(self.requested_sales_ids.ids) > 0:
            product_ids = self.env['product.product']
            for line in self.mapped('requested_sales_ids'):
                product_ids |= line.product_id
                set_lines.append((0, False, self._data_line_product_set_id(line, pricelist_id)))
            if product_ids:
                name = ', '.join([x.name for x in product_ids.mapped('product_tmpl_id')])
        res = {
            'requested_date_id': self.id,
            'name': name,
            'code': self.display_name,
            'partner_id': partner.id,
            'partner_invoice_id': vals.setdefault('partner_invoice_id', addr['invoice']),
            'partner_shipping_id': vals.setdefault('partner_shipping_id', addr['delivery']),
            'pricelist_id': pricelist_id,
            'product_tmpl_id': self._context.get('default_product_tmpl_id', False),
            'state_next': 'progress',
            'set_lines': set_lines,
        }
        # _logger.info("RES %s" % res)
        return res

    @api.model
    def create(self, vals):
        res = super(SaleOrderLineDate, self).create(vals)
        if 'product_set_id' not in vals:
            product_set_id = False
            if res.type_of_group == 'requested':
                product_set_id = self.env['product.set'].search([('requested_date_id', '=', res.id)])
            elif res.type_of_group == 'template' and self._context.get('default_product_tmpl_id'):
                product_set_id = self.env['product.set'].\
                    search([('product_tmpl_id', '=', self._context['default_product_tmpl_id'])])
            elif res.type_of_group == 'both' and self._context.get('default_product_tmpl_id'):
                product_set_id = self.env['product.set'].\
                    search([('product_tmpl_id', '=', self._context['default_product_tmpl_id']),
                            ('requested_date_id', '=', res.id)])
            if not product_set_id:
                product_set_id = self.env['product.set'].create(res._data_product_set_id(vals))
            res.product_set_id = product_set_id
        return res

    @api.multi
    def write(self, vals):
        for record in self:
            if ('product_set_id' not in vals and not record.product_set_id) \
                    or (self._context.get('force_product_set') and not record.product_set_id):
                product_set_id = self.env['product.set'].search([('requested_date_id', '=', record.id)])
                if not product_set_id:
                    product_set_id = self.env['product.set'].create(record._data_product_set_id(vals))
                    record.product_set_id = product_set_id
            elif ('requested_sales_ids' in vals and record.product_set_id) \
                    or (self._context.get('force_product_set') and not record.product_set_id):
                product_set_id = record.product_set_id
                requested_sales_ids = self.env['sale.order.line'].browse(vals['requested_sales_ids'])
                if record.type_of_group in ('template', 'both'):
                    requested_sales_ids = requested_sales_ids.\
                        filtered(lambda r: r.product_id.product_tmpl_id.id == product_set_id.product_tmpl_id.id)
                for line in requested_sales_ids:
                    product_set_line_id = product_set_id.set_lines.filtered(lambda r: r.product_id == line.product_id)
                    if product_set_line_id:
                        product_set_line_id.quantity += line.product_uom_qty
                    else:
                        product_set_id.set_lines.create({
                            self._data_line_product_set_id(line, product_set_id.pricelist_id.id)
                        })
        return super(SaleOrderLineDate, self).write(vals)


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _update_sets_line(self, vals):
        qty = 0.0
        amount_total = 0.0
        for line in self.order_id.order_line. \
                filtered(lambda r: r.product_set_id and r.product_set_id.id == vals['product_set_id']):
            qty += line.product_uom_qty
            amount_total += line.price_subtotal
        vals['pset_quantity'] = qty
        qty = qty == 0.0 and 1.0 or qty
        sets_line = self.order_id.sets_line.filtered(lambda r: r.product_set_id.id == vals['product_set_id'])
        if not sets_line:
            sets_line.create({
                'order_id':self.order_id.id,
                'product_set_id': vals['product_set_id'],
                'quantity': qty,
                'price_unit': amount_total / qty,
                'amount_total': amount_total,
            })
        else:
            sets_line.write({
                'quantity': qty,
                'price_unit': amount_total / qty,
                'amount_total': amount_total,
            })
        return vals

    @api.model
    def create(self, vals):
        res = super(SaleOrderLine, self.with_context(dict(self._context, block_pset=True))).create(vals)
        if 'product_set_id' in vals and vals['product_set_id'] and res.order_id:
            qty = res._update_sets_line(vals)['pset_quantity']
            res.pset_quantity = qty
        if 'requested_date_ids' in vals:
            res.requested_date_ids.with_context(dict(self._context,
                                                     force_product_set=True,
                                                     default_product_tmpl_id=res.product_id.product_tmpl_id.id)).write({})
            if len(res.requested_date_ids.ids) > 0:
                res.product_set_id = res.requested_date_ids[0].product_set_id
        return res

    @api.multi
    def write(self, vals):
        res = super(SaleOrderLine, self.with_context(dict(self._context, block_pset=True))).write(vals)
        for record in self:
            if 'requested_date_ids' in vals:
                # requested_date_ids = self.env['sale.order.line.dates'].browse(vals['requested_date_ids'])
                record.requested_date_ids.\
                    with_context(dict(self._context,
                                      force_product_set=True,
                                      default_product_tmpl_id=record.product_id.product_tmpl_id.id)).write({})
                if len(record.requested_date_ids.ids) > 0:
                    record.product_set_id = record.requested_date_ids[0].product_set_id
            if 'product_set_id' in vals and vals['product_set_id']:
                if 'invoice_lines' in vals or len(record.invoice_lines.ids) > 0:
                    if vals.get('invoice_lines', False):
                        invoice_lines = self.env['account.invoice.line'].browse(vals['invoice_lines'])
                    else:
                        invoice_lines = record.invoice_lines
                    invoice_ids = invoice_lines.mapped('invoice_id')
                    for line in invoice_lines:
                        line.write({
                            'product_set_id': vals['product_set_id'],
                        })
                    for inv in invoice_ids:
                        inv_qty = 0.0
                        amount_total = 0.0
                        for line in inv.invoice_line_ids. \
                                filtered(lambda r: r.product_set_id and r.product_set_id.id == vals['product_set_id']):
                            inv_qty += line.quantity
                            amount_total += line.price_subtotal
                        sets_line = inv.mapped('sets_line'). \
                            filtered(lambda r: r.product_set_id.id == vals['product_set_id'])
                        if not sets_line:
                            inv.sets_line.create({
                                'product_set_id': vals['product_set_id'],
                                'quantity': inv_qty,
                                # 'price_unit': amount_total / inv_qty,
                                'amount_total': amount_total,
                                'invoice_id': inv.id,
                            })
                        else:
                            sets_line.write({
                                'quantity': inv_qty,
                                'price_unit': amount_total / inv_qty,
                                'amount_total': amount_total,
                            })
                qty = record._update_sets_line(vals)['pset_quantity']
                record.pset_quantity = qty
        return res
