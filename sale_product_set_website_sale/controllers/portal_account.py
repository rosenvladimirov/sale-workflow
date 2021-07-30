# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.http import request


class PortalAccount(CustomerPortal):
    
    def _get_account_invoice_domain(self):
        partner = request.env.user.partner_id
        user = request.env.user
        sale = request.env['sale.order'].sudo().search([('external_user_id', '=', user.id)])
        sale_line = request.env['sale.order.line'].sudo()
        for line in sale.mapped('order_line'):
            sale_line |= line
        invoice_line = request.env['account.invoice.line'].search([('sale_line_ids', 'in', sale_line.ids)])
        inv = invoice_line.mapped('invoice_id')
        domain = [
            ('type', 'in', ['out_invoice', 'out_refund']),
            ('message_partner_ids', 'child_of', [partner.commercial_partner_id.id]),
            ('state', 'in', ['open', 'paid', 'cancel']),
            ('id', 'in', inv.ids)
        ]
        return domain
