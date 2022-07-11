# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp
from odoo.osv import expression


class SaleOrderLineDate(models.Model):
    _name = "sale.order.line.dates"
    _description = "Requested dates plan"
    _order = "requested_date"

    requested_date = fields.Date(required=True)
    date_produced = fields.Date(string='Produced Date', required=True)
    date_confirmed = fields.Date(string='Confirmed Date', required=True, index=True)
    product_uom_qty = fields.Float(string='Quantity', digits=dp.get_precision('Product Unit of Measure'), required=True, default=1.0)
    note = fields.Text("Note", translate=True)
    name = fields.Char('Customer reference')
    separate = fields.Boolean('Separate picking')
    display_name = fields.Char('Name', compute="_compute_display_name")
    requested_sales_ids = fields.Many2many(comodel_name="sale.order.line",
                                          relation='sale_order_line_sale_order_line_dates_rel',
                                          column1='sale_order_line_dates_id',
                                          column2='sale_order_line_id',
                                          string="Used id sale order line")
    sale_product_uom_qty = fields.Float(string='Sale Quantity', digits=dp.get_precision('Product Unit of Measure'),
                                        compute="_sale_product_uom_qty")

    @api.multi
    def _compute_display_name(self):
        for record in self:
            if record.requested_date and (record.name or record.product_uom_qty):
                record.display_name = "%s::%s" % (self.env["res.lang"].datetime_formatter(record.requested_date, template="MODE_DATE"), record.name or record.product_uom_qty)
            elif record.requested_date:
                record.display_name = "%s" % (self.env["res.lang"].datetime_formatter(record.requested_date, template="MODE_DATE"))
            else:
                record.display_name = record.name

    @api.multi
    def _sale_product_uom_qty(self):
        for record in self:
            record.sale_product_uom_qty = sum([x.product_uom_qty for x in record.requested_sales_ids])

    @api.depends('requested_date', 'name')
    def name_get(self):
        res = []
        for ref in self:
            if ref.name or ref.product_uom_qty:
                res.append((ref.id, "%s::%s" % (self.env["res.lang"].datetime_formatter(ref.requested_date, template="MODE_DATE"), ref.name or ref.product_uom_qty)))
            else:
                res.append((ref.id, "%s" % (self.env["res.lang"].datetime_formatter(ref.requested_date, template="MODE_DATE"))))
        return res

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        args = args or []
        domain = []
        if name:
            domain = ['|', ('requested_date', operator, name), ('name', operator, name)]
            if operator in expression.NEGATIVE_TERM_OPERATORS:
                domain = ['&', '!'] + domain[1:]
        requested_date = self.search(domain + args, limit=limit)
        return requested_date.name_get()


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    requested_date_ids = fields.Many2many(comodel_name="sale.order.line.dates",
                                          relation='sale_order_line_sale_order_line_dates_rel',
                                          column1='sale_order_line_id',
                                          column2='sale_order_line_dates_id',
                                          string="Requested dates plan")
    has_customer_rdate = fields.Boolean(compute="_compute_has_customer_rdate")

    @api.multi
    def _compute_has_customer_rdate(self):
        for record in self:
            record.has_customer_rdate = len([x.id for x in record.requested_date_ids]) > 0

    @api.multi
    def _prepare_procurement_values(self, group_id=False):
        vals = super(SaleOrderLine, self).\
            _prepare_procurement_values(group_id)
        if self.requested_date_ids and self.requested_date_ids.filtered(lambda r: r.separate):
            # (4, self.requested_date_ids.filtered(lambda r: r.separate).ids)
            requested_date_ids = self.requested_date_ids.filtered(lambda r: r.separate)
            vals.update({'date_planned': requested_date_ids[0].date_confirmed,
                         'requested_date_id': requested_date_ids[0].id})
        return vals
