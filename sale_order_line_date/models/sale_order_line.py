# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp


class SaleOrderLineDate(models.Model):
    _name = "sale.order.line.dates"
    _description = "Requested dates plan"
    _order = "requested_date"

    requested_date = fields.Date(required=True)
    date_confirmed = fields.Date(string='Confirmed Date', required=True, index=True)
    product_uom_qty = fields.Float(string='Quantity', digits=dp.get_precision('Product Unit of Measure'), required=True, default=1.0)
    note = fields.Text("Note", translate=True)
    name = fields.Char('Customer reference')
    separate = fields.Boolean('Separate picking')

    @api.depends('requested_date', 'name')
    def name_get(self):
        res = []
        for ref in self:
            if ref.name or ref.product_uom_qty:
                res.append((ref.id, "%s::%s" % (self.env["res.lang"].datetime_formatter(ref.requested_date, template="MODE_DATE"), ref.name or ref.product_uom_qty)))
            else:
                res.append((ref.id, "%s" % (self.env["res.lang"].datetime_formatter(ref.requested_date, template="MODE_DATE"))))
        return res


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    requested_date_ids = fields.Many2many("sale.order.line.dates", string="Requested dates plan")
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
