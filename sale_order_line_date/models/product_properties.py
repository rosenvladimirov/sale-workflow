# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.osv import expression
from odoo import fields, models, api, tools, _

from odoo.addons import decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class ProductProperties(models.Model):
    _inherit = "product.properties"

    requested_date_id = fields.Many2one("sale.order.line.dates", "Requested dates plan")

    @api.multi
    def _get_type_field_properties(self):
        super(ProductProperties, self)._get_type_field_properties()
        for field_name in self:
            if not field_name.model_obj_id and field_name.type_field_model == 'sale.order.line.dates':
                field_name.model_obj_id = field_name.requested_date_id.id

    def _set_model_obj_id(self):
        super(ProductProperties, self)._set_model_obj_id()
        for rec in self:
            if not rec.model_obj_id and rec.type_field_model == 'sale.order.line.dates':
                rec.model_obj_id = rec.requested_date_id.id

    # @api.model
    # def get_print_ids(self, print_ids, res, lines, mode=None):
    #     print_ids = super(ProductProperties, self).get_print_ids(print_ids, res, lines, mode=mode)
    #     requested_date_ids = False
    #     if res._name == 'sale.order':
    #         requested_date_ids = lines.mapped('requested_date_ids')
    #     elif res._name == 'account.invoice' and res.type in ('out_invoice', 'out_refund'):
    #         requested_date_ids = lines.mapped('sale_line_id').mapped('requested_date_ids')
    #
    #     for r in requested_date_ids:
    #         if print_ids:
    #             print_ids |= r.product_properties_ids
    #         else:
    #             print_ids = r.product_properties_ids
    #     # _logger.info("PRINT PROPERTIES %s(%s)" % (print_ids, product_set_ids))
    #     return print_ids

    # @api.model
    # def set_all_print_properties(self, res, lines, mode=None, default_res_model_id=False):
    #     print_properties = super(ProductProperties, self).\
    #         set_all_print_properties(res, lines, mode=mode, default_res_model_id=default_res_model_id)
    #     if print_properties:
    #         for print in print_properties:
    #             print[2].update({
    #                 'print_set': True,
    #             })
    #     return print_properties


class ProductPropertiesType(models.Model):
    _inherit = "product.properties.type"

    def _get_type_field_model_id(self):
        return [('model', 'in', ['product.product', 'product.template', 'product.pricelist.item', 'sale.order.line',
                                 'account.invoice.line', 'purchase.order.line', 'stock.move.line', 'product.set',
                                 'sale.order.line.dates'])]

    type_field_model_id = fields.Many2one('ir.model', string='Target/Source Odoo model', domain=_get_type_field_model_id)


class ProductPropertiesCategory(models.Model):
    _inherit = "product.properties.category"

    applicability = fields.Selection(selection_add=[
            ('dates', 'Requested dates plan')])


class ProductPropertiesStatic(models.Model):
    _inherit = "product.properties.static"

    dates_line = fields.Many2many('sale.order.line.dates', string='Add Requested dates plan',
                                 help='Add Requested dates plan to expand on printing')


class ProductPropertiesPrint(models.Model):
    _inherit = "product.properties.print"

    print_dates = fields.Boolean('Print on Requested dates plan')

    def get_print_static_properties(self, source=False):
        if source and source._name == 'sale.order.line.dates':
            return [x.static_field for x in self if x.static_field and x.print_dates]
        return [x.static_field for x in self if x.static_field and x.print]
